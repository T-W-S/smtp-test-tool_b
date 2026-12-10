"""Tests for settings and template management routes."""

from __future__ import annotations

import pytest

from smtp_tool.services import config_service


class TestSettingsRoutes:
    """Test POST /update_settings."""

    def test_update_settings_redirect(self, client):
        response = client.post(
            "/update_settings",
            data={
                "send_hostname": "myhost",
                "default_sender": "sender@example.com",
                "log_level": "DEBUG",
                "log_retention_days": "60",
                "log_smtp_traffic": "on",
                "max_attachment_size_mb": "20",
            },
        )
        # Should redirect to advanced_settings
        assert response.status_code == 302

    def test_update_settings_persists(self, client, app):
        client.post(
            "/update_settings",
            data={
                "send_hostname": "custom-host",
                "default_sender": "custom@example.com",
                "log_level": "WARNING",
                "log_retention_days": "7",
                "max_attachment_size_mb": "5",
            },
        )

        with app.app_context():
            settings = config_service.get_settings()
            assert settings["send_hostname"] == "custom-host"
            assert settings["default_sender"] == "custom@example.com"
            assert settings["log_level"] == "WARNING"


class TestRetiredTemplateRoutes:
    """Retired web endpoints must not expose or modify stored templates."""

    @pytest.mark.parametrize("method,path", [
        ("GET", "/templates"),
        ("POST", "/add_template"),
        ("POST", "/delete_template/legacy"),
        ("GET", "/get_template/legacy"),
        ("GET", "/get_template/nonexistent"),
    ])
    def test_retired_routes(self, client, app, method, path):
        with app.app_context():
            assert config_service.add_template({
                "name": "legacy", "subject": "Original",
                "body_type": "plain", "body": "Preserved content",
            })
        response = client.open(path, method=method, data={
            "name": "legacy", "subject": "Changed", "body": "Changed",
        } if method == "POST" else None)
        assert response.status_code == 404
        with app.app_context():
            template = config_service.get_template("legacy")
            assert template["subject"] == "Original"
            assert template["body"] == "Preserved content"
            assert len(config_service.get_templates()) == 1


class TestLogRoutes:
    """Test log-related routes."""

    def test_clear_logs_redirect(self, client):
        response = client.post("/clear_logs")
        assert response.status_code == 302

    def test_clear_logs_clears_data(self, client, app):
        with app.app_context():
            config_service.add_log_entry(
                {
                    "timestamp": "2024-01-01 00:00:00",
                    "profile": "p",
                    "server": "s",
                    "sender": "sender@example.com",
                    "recipients": [],
                    "subject": "Test",
                    "status": "Success",
                    "smtp_log": [],
                }
            )
            assert len(config_service.get_logs()) == 1

        client.post("/clear_logs")

        with app.app_context():
            assert len(config_service.get_logs()) == 0


def test_advanced_settings_runtime_and_default_sender(client, app):
    import logging
    root = logging.getLogger()
    previous = root.level
    handlers = [(handler, handler.level) for handler in root.handlers]
    try:
        response = client.post("/update_settings", data={
            "send_hostname": "probe.example.com",
            "default_sender": "probe@example.com",
            "log_level": "DEBUG",
            "log_retention_days": "7",
            "log_smtp_traffic": "on",
            "log_message_content": "on",
            "max_attachment_size_mb": "12",
        })
        assert response.status_code == 302
        assert root.level == logging.DEBUG
        with app.app_context():
            settings = config_service.get_settings()
            assert settings["log_retention_days"] == 7
            assert settings["max_attachment_size_mb"] == 12
            assert settings["log_smtp_traffic"] is True
            assert settings["log_message_content"] is True
        assert b'value="probe@example.com"' in client.get("/").data
    finally:
        root.setLevel(previous)
        for handler, level in handlers:
            handler.setLevel(level)


@pytest.mark.parametrize("field,value", [
    ("log_level", "INVALID"),
    ("log_retention_days", "0"),
    ("log_retention_days", "366"),
    ("max_attachment_size_mb", "0"),
    ("max_attachment_size_mb", "101"),
    ("send_hostname", "invalid host"),
])
def test_invalid_advanced_settings_preserve_configuration(client, app, field, value):
    with app.app_context():
        before = config_service.get_settings()
    data = {
        "send_hostname": "probe.example.com",
        "default_sender": "probe@example.com",
        "log_level": "INFO",
        "log_retention_days": "7",
        "max_attachment_size_mb": "12",
    }
    data[field] = value
    assert client.post("/update_settings", data=data).status_code == 302
    with app.app_context():
        assert config_service.get_settings() == before


def test_log_retention_removes_expired_entries(app):
    from datetime import UTC, datetime, timedelta
    from smtp_tool.models import LogEntry, db
    with app.app_context():
        assert config_service.update_settings({"log_retention_days": 7})
        assert config_service.add_log_entry({"subject": "Expired"})
        assert config_service.add_log_entry({"subject": "Recent"})
        expired = LogEntry.query.filter_by(subject="Expired").one()
        expired.created_at = datetime.now(UTC) - timedelta(days=8)
        db.session.commit()
        assert [entry["subject"] for entry in config_service.get_logs()] == ["Recent"]
        assert LogEntry.query.filter_by(subject="Expired").count() == 0
