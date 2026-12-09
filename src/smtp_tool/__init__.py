"""SMTP Test Tool application factory.

Provides :func:`create_app` which configures Flask, initialises extensions,
registers all blueprints and sets up logging.
"""

from __future__ import annotations

import json
import logging
import logging.handlers
import os
import secrets
from urllib.request import urlopen
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request

from smtp_tool.models import db


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Flask application.

    Parameters
    ----------
    test_config:
        Optional mapping of config overrides.  When provided, its values
        take precedence over defaults and environment variables.
    """
    # Resolve paths -------------------------------------------------------
    config_dir = os.environ.get(
        "SMTP_CONFIG_DIR",
        str(Path.home() / ".smtp_tool"),
    )
    Path(config_dir).mkdir(parents=True, exist_ok=True)

    db_path = Path(config_dir) / "smtp_tool.db"
    db_uri = f"sqlite:///{db_path}"

    # Create Flask app ----------------------------------------------------
    pkg_dir = Path(__file__).resolve().parent
    app = Flask(
        __name__,
        template_folder=str(pkg_dir / "templates"),
        static_folder=str(pkg_dir / "static"),
    )

    # Core config ---------------------------------------------------------
    app.config["SECRET_KEY"] = os.environ.get("SESSION_SECRET") or secrets.token_hex(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = os.environ.get("SESSION_COOKIE_SECURE", "").lower() in {"1", "true", "yes"}
    app.config["MAILPIT_API_ENABLED"] = os.environ.get("MAILPIT_API_ENABLED", "").lower() in {"1", "true", "yes"}
    app.config["MAILPIT_UI_PORT"] = os.environ.get("MAILPIT_UI_PORT", "")
    app.config["MAILPIT_UI_URL"] = os.environ.get("MAILPIT_UI_URL", "")
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB
    app.config["SQLALCHEMY_DATABASE_URI"] = db_uri
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Allow test_config to override anything, including the DB URI --------
    if test_config is not None:
        app.config.update(test_config)

    from smtp_tool.services.credentials import load_key

    app.extensions["credential_cipher"] = load_key(Path(config_dir), app.testing)

    # Logging -------------------------------------------------------------
    _configure_logging(app)

    # Database ------------------------------------------------------------
    db.init_app(app)

    with app.app_context():
        db.create_all()

        # Migrate legacy JSON files (idempotent) --------------------------
        from smtp_tool.services import config_service

        config_service.migrate_from_json(config_dir)

        # Seed default templates if the table is empty --------------------
        config_service.init_default_templates()
        if os.environ.get("MAILPIT_SEED_PROFILE", "").lower() in {"1", "true", "yes"}:
            config_service.init_mailpit_profile()

    @app.before_request
    def refresh_runtime_settings():
        from smtp_tool.services.config_service import get_settings
        if request.endpoint == "email.send_email":
            limit = max(1, min(100, int(get_settings().get("max_attachment_size_mb", 10))))
            request.max_content_length = (limit + 2) * 1024 * 1024
        if not app.testing:
            apply_log_level(get_settings().get("log_level", "INFO"))

    @app.errorhandler(413)
    def request_too_large(error):
        return jsonify({"success": False, "message": "Upload exceeds the request size limit"}), 413

    # Request cache for duplicate prevention (shared mutable dict) --------
    app.extensions["request_cache"] = {}

    # SMTP service singleton ----------------------------------------------
    from smtp_tool.services.smtp_service import SMTPService

    app.extensions["smtp_service"] = SMTPService()

    # Register blueprints (no URL prefix -- routes stay at current paths) -
    # Blueprint modules may not exist yet during incremental migration;
    # import errors are logged and silently skipped so that the CLI and
    # other non-web entry points can still use the app context.
    _blueprint_imports: list[tuple[str, str]] = [
        ("smtp_tool.blueprints.email", "email_bp"),
        ("smtp_tool.blueprints.profiles", "profiles_bp"),
        ("smtp_tool.blueprints.templates_bp", "templates_bp"),
        ("smtp_tool.blueprints.settings", "settings_bp"),
        ("smtp_tool.blueprints.logs", "logs_bp"),
        ("smtp_tool.blueprints.addresses", "addresses_bp"),
    ]

    import importlib as _importlib

    for _module_path, _attr_name in _blueprint_imports:
        try:
            _mod = _importlib.import_module(_module_path)
            _bp = getattr(_mod, _attr_name)
            app.register_blueprint(_bp)
        except (ImportError, AttributeError) as _exc:
            logging.getLogger(__name__).debug(
                "Skipping blueprint %s.%s: %s", _module_path, _attr_name, _exc
            )

    @app.get("/api/mailpit/status")
    def mailpit_status():
        """Read only inbox counts from the fixed internal Mailpit endpoint."""
        if not app.config["MAILPIT_API_ENABLED"]:
            return jsonify({"available": False, "enabled": False})
        try:
            with urlopen("http://mailpit:8025/api/v1/messages?limit=1", timeout=2) as response:
                data = json.load(response)
            total = int(data["total"])
            unread = int(data["unread"])
            return jsonify({"available": True, "enabled": True, "total": total, "unread": unread})
        except (OSError, ValueError, KeyError, TypeError):
            return jsonify({"available": False, "enabled": True}), 503

    # Health-check route (registered directly on app) ---------------------
    @app.route("/health_check")
    def health_check() -> tuple:
        """Simple health check endpoint for Docker and monitoring."""
        # Verify DB connectivity
        db_ok = True
        try:
            db.session.execute(db.text("SELECT 1"))
        except Exception:
            db_ok = False

        status = "ok" if db_ok else "degraded"
        payload = {
            "status": status,
            "version": "2.0.0",
            "timestamp": datetime.now().isoformat(),
        }
        code = 200 if db_ok else 503
        return jsonify(payload), code

    return app


# -----------------------------------------------------------------------
# Logging helper
# -----------------------------------------------------------------------


class _JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info and record.exc_info[1]:
            log_data["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_data)


def _configure_logging(app: Flask) -> None:
    log_dir_path = Path(os.environ.get("SMTP_LOG_DIR", "."))
    log_dir_path.mkdir(parents=True, exist_ok=True)

    log_level_name = os.environ.get("LOG_LEVEL", "DEBUG").upper()
    log_level = getattr(logging, log_level_name, logging.DEBUG)

    text_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    is_production = not app.debug and not app.testing

    file_handler = logging.handlers.RotatingFileHandler(
        str(log_dir_path / "smtp_tool.log"),
        maxBytes=10_485_760,
        backupCount=5,
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(_JSONFormatter() if is_production else text_formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(log_level)
    stream_handler.setFormatter(text_formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    if not root_logger.handlers:
        root_logger.addHandler(file_handler)
        root_logger.addHandler(stream_handler)


def apply_log_level(name):
    """Apply the persisted level to application logging in this worker."""
    level = getattr(logging, str(name).upper(), logging.INFO)
    if not isinstance(level, int):
        level = logging.INFO
    root = logging.getLogger()
    root.setLevel(level)
    for handler in root.handlers:
        handler.setLevel(level)
