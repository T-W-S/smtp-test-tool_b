"""Email sending routes."""

from __future__ import annotations

import hashlib
import json
import logging
import socket
import time
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from werkzeug.utils import secure_filename

from flask import (
    Blueprint,
    current_app,
    jsonify,
    render_template,
    request,
)

from smtp_tool.services import config_service
from smtp_tool.services.email_validator import validate_email

logger = logging.getLogger(__name__)

REQUEST_CACHE_WINDOW_SECS: int = 8
REQUEST_CACHE_TTL_SECS: int = 30

email_bp = Blueprint("email", __name__)


# -----------------------------------------------------------------------
# GET /  --  main page
# -----------------------------------------------------------------------


@email_bp.route("/")
def index():
    """Render the main page for sending emails."""
    smtp_profiles = config_service.get_profiles(include_passwords=False)
    settings = config_service.get_settings()

    saved_senders = settings.get("saved_senders", [])
    saved_recipients = settings.get("saved_recipients", [])
    default_sender = settings.get("default_sender", "")

    return render_template(
        "index.html",
        smtp_profiles=smtp_profiles,
        saved_senders=saved_senders,
        saved_recipients=saved_recipients,
        default_sender=default_sender,
    )


# -----------------------------------------------------------------------
# POST /send_email
# -----------------------------------------------------------------------


@email_bp.route("/send_email", methods=["POST"])
def send_email():
    """API endpoint to send an email."""
    request_cache: dict = current_app.extensions["request_cache"]
    smtp_service = current_app.extensions["smtp_service"]

    # --- duplicate prevention -------------------------------------------
    current_time = time.time()

    form_items = sorted(
        [(k, v) for k, v in request.form.items() if k != "timestamp"]
    )
    form_string = str(form_items)
    request_id = hashlib.sha256(form_string.encode()).hexdigest()[:12]

    if request_id in request_cache:
        cache_entry = request_cache[request_id]
        if current_time - cache_entry["time"] < REQUEST_CACHE_WINDOW_SECS:
            logger.warning("BLOCKING duplicate request: %s", request_id)
            return jsonify(cache_entry["result"])

    # Clean old entries (keep last 30 seconds)
    stale_keys = [
        k
        for k, v in request_cache.items()
        if current_time - v.get("time", 0) >= REQUEST_CACHE_TTL_SECS
    ]
    for k in stale_keys:
        del request_cache[k]

    # --- process request ------------------------------------------------
    body_type = request.form.get("body_type", "plain")
    if body_type == "html":
        logger.info("Processing HTML email")

    attachment_dir = None
    try:
        profile_name = request.form.get("profile")
        sender = request.form.get("sender", "")
        recipients_str = request.form.get("recipients", "")
        recipients = recipients_str.split(",") if recipients_str else []

        cc_str = request.form.get("cc", "")
        cc = cc_str.split(",") if cc_str else []

        bcc_str = request.form.get("bcc", "")
        bcc = bcc_str.split(",") if bcc_str else []

        subject = request.form.get("subject", "")
        body_type = request.form.get("body_type", "plain")
        body = request.form.get("body", "")

        # Validate email addresses
        all_recipients = recipients + cc + bcc
        for email in all_recipients + [sender]:
            if email and email.strip():
                try:
                    validate_email(email.strip())
                except Exception as e:
                    return jsonify(
                        {
                            "success": False,
                            "message": f"Invalid email address: {email} - {e}",
                        }
                    )

        # Get profile configuration
        profile = config_service.get_profile(profile_name)
        if not profile:
            return jsonify(
                {"success": False, "message": f"Profile {profile_name} not found"}
            )

        settings = config_service.get_settings()
        attachment_limit = int(settings.get("max_attachment_size_mb", 10)) * 1024 * 1024

        # File attachments
        attachments: list[str] = []
        attachment_dir = TemporaryDirectory(prefix="smtp-attachments-")

        def attachment_path(filename: str) -> Path:
            directory = Path(attachment_dir.name) / str(len(attachments))
            directory.mkdir()
            return directory / (secure_filename(filename) or "attachment")
        if "attachments" in request.files:
            files = request.files.getlist("attachments")
            for file in files:
                if file.filename:
                    temp_path = str(attachment_path(file.filename))
                    file.save(temp_path)
                    attachments.append(temp_path)

        # Special attachment
        special_attachment = request.form.get("special_attachment")
        if special_attachment:
            try:
                attachment_data = json.loads(special_attachment)
                attachment_type = attachment_data.get("type")

                if attachment_type == "pdf" and attachment_data.get("malformed") is True and not attachment_data.get("active_content"):
                    filename, data = smtp_service.create_pdf_attachment(
                        malformed=True,
                    )
                    temp_path = str(attachment_path(filename))
                    with open(temp_path, "wb") as f:
                        f.write(data)
                    attachments.append(temp_path)

                elif attachment_type == "eicar":
                    filename, data = smtp_service.create_eicar_attachment()
                    temp_path = str(attachment_path(filename))
                    with open(temp_path, "wb") as f:
                        f.write(data)
                    attachments.append(temp_path)
                else:
                    return jsonify({"success": False, "message": "Unsupported special attachment"})
            except Exception as e:
                logger.exception("Failed to create special attachment: %s", e)
                return jsonify({"success": False, "message": "Failed to create special attachment"})

        # Enforce the combined allowance for uploaded and generated attachments.
        if sum(Path(path).stat().st_size for path in attachments) > attachment_limit:
            return jsonify({"success": False, "message": "Attachment exceeds configured size limit"})
        for attachment in attachments:
            if Path(attachment).stat().st_size > attachment_limit:
                return jsonify({"success": False, "message": "Attachment exceeds configured size limit"})

        # Custom headers
        custom_headers: dict[str, str] = {}
        if request.form.get("custom_headers"):
            try:
                custom_headers_str = request.form.get("custom_headers")
                if custom_headers_str:
                    custom_headers = json.loads(custom_headers_str)
            except Exception as e:
                logger.warning("Failed to parse custom headers: %s", e)

        # Send email
        result = smtp_service.send_email(
            server=profile["server"],
            port=profile["port"],
            use_tls=profile["use_tls"],
            use_ssl=profile["use_ssl"],
            username=profile["username"],
            password=profile["password"],
            sender=sender,
            recipients=recipients,
            cc=cc,
            bcc=bcc,
            subject=subject,
            body=body,
            body_type=body_type,
            attachments=attachments,
            hostname=settings.get("send_hostname"),
            custom_headers=custom_headers,
            no_tls_verify=profile.get("no_tls_verify", False),
        )

        if result["success"]:
            log_entry: dict = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "profile": profile_name,
                "server": f"{profile['server']}:{profile['port']}",
                "sender": sender,
                "recipients": recipients,
                "cc": cc,
                "bcc": bcc,
                "subject": subject,
                "status": "Success",
                "attachments": (
                    [Path(att).name for att in attachments]
                    if attachments
                    else []
                ),
                "message_id": result.get("message_id", ""),
                "smtp_log": result.get("smtp_log", []) if settings.get("log_smtp_traffic", True) else [],
            }

            if settings.get("log_message_content", False):
                log_entry["body"] = body
                log_entry["body_type"] = body_type

            config_service.add_log_entry(log_entry)

            success_result = {"success": True, "message": "Email accepted by SMTP server (delivery not confirmed)"}
            request_cache[request_id] = {
                "time": current_time,
                "result": success_result,
            }
            return jsonify(success_result)
        else:
            log_entry = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "profile": profile_name,
                "server": f"{profile['server']}:{profile['port']}",
                "sender": sender,
                "recipients": recipients,
                "cc": cc,
                "bcc": bcc,
                "subject": subject,
                "status": "Partial" if result.get("partial") else "Failed",
                "message_id": result.get("message_id", ""),
                "error": result["error"],
                "attachments": (
                    [Path(att).name for att in attachments]
                    if attachments
                    else []
                ),
                "smtp_log": result.get("smtp_log", []) if settings.get("log_smtp_traffic", True) else [],
            }
            if settings.get("log_message_content", False):
                log_entry["body"] = body
                log_entry["body_type"] = body_type
            config_service.add_log_entry(log_entry)

            failure_result = {
                "success": False,
                "message": result["error"] if result.get("partial") else f"Email failed: {result['error']}",
                "partial": result.get("partial", False),
                "accepted_recipients": result.get("accepted_recipients", []),
                "rejected_recipients": result.get("rejected_recipients", {}),
            }
            request_cache[request_id] = {
                "time": current_time,
                "result": failure_result,
            }
            return jsonify(failure_result)

    except Exception as e:
        logger.exception("Error sending email")

        exception_result = {"success": False, "message": f"Email failed: {e}"}
        request_cache[request_id] = {
            "time": current_time,
            "result": exception_result,
        }
        return jsonify(exception_result)
    finally:
        if attachment_dir is not None:
            attachment_dir.cleanup()


# -----------------------------------------------------------------------
# POST /test_connection
# -----------------------------------------------------------------------


@email_bp.route("/test_connection", methods=["POST"])
def test_connection():
    """API endpoint to test an SMTP connection."""
    smtp_service = current_app.extensions["smtp_service"]

    try:
        profile_name = request.form.get("profile")
        profile = config_service.get_profile(profile_name)

        if not profile:
            return jsonify(
                {"success": False, "message": f"Profile {profile_name} not found"}
            )

        settings = config_service.get_settings()

        result = smtp_service.test_connection(
            server=profile["server"],
            port=profile["port"],
            use_tls=profile["use_tls"],
            use_ssl=profile["use_ssl"],
            username=profile["username"],
            password=profile["password"],
            hostname=settings.get("send_hostname"),
            no_tls_verify=profile.get("no_tls_verify", False),
        )

        return jsonify(result)

    except Exception as e:
        logger.exception("Error testing connection")
        return jsonify({"success": False, "message": f"An error occurred: {e}"})


# -----------------------------------------------------------------------
# GET /get_test_data
# -----------------------------------------------------------------------


@email_bp.route("/get_test_data")
def get_test_data():
    """API endpoint to get test email data for special test emails."""
    smtp_service = current_app.extensions["smtp_service"]

    try:
        test_type = request.args.get("test_type")
        settings = config_service.get_settings()
        default_sender = settings.get(
            "default_sender", f"smtp@{socket.getfqdn()}"
        )

        recipient = request.args.get("recipient", default_sender)

        # Base test data
        test_data: dict = {
            "sender": default_sender,
            "recipients": [recipient],
            "cc": [],
            "bcc": [],
            "body_type": "plain",
        }

        if test_type == "plain":
            test_data.update({"subject": "Plain Text Test", "body": "This is a plain text SMTP test message."})
        elif test_type == "html":
            test_data.update({"subject": "HTML Email Test", "body": "<html><body><h1>HTML email test</h1><p>This is an SMTP test message.</p></body></html>", "body_type": "html"})
        elif test_type == "pdf-malformed":
            test_data.update(
                {
                    "subject": "Malformed PDF Test",
                    "body": "This email contains a malformed PDF attachment intended for testing how systems handle invalid PDFs.",
                    "special_attachment": {
                        "type": "pdf",
                        "malformed": True,
                    },
                }
            )

        elif test_type == "eicar":
            test_data.update(
                {
                    "subject": "EICAR Antivirus Test File",
                    "body": (
                        "This email contains the EICAR antivirus test file as an attachment.\n"
                        "\n"
                        "The EICAR test file is a standard test file developed by the European "
                        "Institute for Computer Antivirus Research to safely test antivirus "
                        "software without using actual malware.\n"
                        "\n"
                        "When this email is delivered, most antivirus systems should detect the "
                        "attachment as a threat, even though it's completely harmless.\n"
                        "\n"
                        "Note: Your email system or antivirus might block this email entirely."
                    ),
                    "special_attachment": {"type": "eicar"},
                }
            )

        elif test_type == "spf":
            sender = request.args.get("sender") or "spf-test@example.com"
            validate_email(sender)
            spf_test = smtp_service.create_spf_test_email(recipient, sender)
            test_data.update(spf_test)

        else:
            return jsonify(
                {"success": False, "message": f"Unknown test type: {test_type}"}
            )

        return jsonify({"success": True, "test_data": test_data})

    except Exception as e:
        logger.exception("Error getting test data")
        return jsonify({"success": False, "message": f"An error occurred: {e}"})


@email_bp.get("/api/email-security/dns")
def email_security_dns():
    from smtp_tool.services.dns_diagnostics import lookup_security
    try:
        return jsonify(lookup_security(request.args.get("type", ""), request.args.get("domain", ""), request.args.get("selector", ""), modern=request.args.get("standard") == "9989"))
    except ValueError as exc:
        return jsonify({"success": False, "message": str(exc)}), 400


@email_bp.get("/email-security")
def email_security_page():
    return render_template("email_security.html")


@email_bp.post("/api/email-security/spf")
def email_security_spf():
    from smtp_tool.services.auth_diagnostics import evaluate_spf
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict) or any(not isinstance(data.get(k, ""), str) for k in ("ip", "sender", "helo")):
        return jsonify({"success": False, "message": "Invalid input"}), 400
    try:
        return jsonify(evaluate_spf(data.get("ip", ""), data.get("sender", ""), data.get("helo", "")))
    except ValueError as exc:
        return jsonify({"success": False, "message": str(exc)}), 400


@email_bp.post("/api/email-security/headers")
def email_security_headers():
    from smtp_tool.services.auth_diagnostics import inspect_headers
    upload = request.files.get("message")
    if upload is None:
        return jsonify({"success": False, "message": "Supply a message file"}), 400
    try:
        return jsonify(inspect_headers(upload.stream.read(2 * 1024 * 1024 + 1)))
    except ValueError as exc:
        return jsonify({"success": False, "message": str(exc)}), 400


@email_bp.post("/api/email-security/dkim")
def email_security_dkim():
    from smtp_tool.services.auth_diagnostics import verify_dkim
    upload = request.files.get("message")
    if upload is None:
        return jsonify({"success": False, "message": "Supply an original EML file"}), 400
    try:
        return jsonify(verify_dkim(upload.stream.read(2 * 1024 * 1024 + 1)))
    except ValueError as exc:
        return jsonify({"success": False, "message": str(exc)}), 400


@email_bp.post("/api/email-security/alignment")
def email_security_alignment():
    from smtp_tool.services.auth_diagnostics import evaluate_alignment
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"success": False, "message": "Invalid input"}), 400
    keys = ("from_domain", "spf_domain", "dkim_domain", "aspf", "adkim", "standard")
    if any(not isinstance(data.get(k, ""), str) for k in keys) or any(type(data.get(k)) is not bool for k in ("spf_pass", "dkim_pass")):
        return jsonify({"success": False, "message": "Invalid input"}), 400
    try:
        return jsonify(evaluate_alignment(data.get("from_domain", ""), data.get("spf_domain", ""), data["spf_pass"], data.get("dkim_domain", ""), data["dkim_pass"], data.get("aspf", "r"), data.get("adkim", "r"), data.get("standard", "7489")))
    except ValueError as exc:
        return jsonify({"success": False, "message": str(exc)}), 400


@email_bp.post("/api/email-security/analyze")
def email_security_analyze():
    from smtp_tool.services.auth_diagnostics import analyze_message
    upload = request.files.get("message")
    if upload is None:
        return jsonify({"success": False, "message": "Supply an original EML file"}), 400
    try:
        return jsonify(analyze_message(upload.stream.read(2 * 1024 * 1024 + 1),
                                       request.form.get("ip", ""), request.form.get("sender", ""),
                                       request.form.get("helo", ""), request.form.get("standard", "7489")))
    except ValueError as exc:
        return jsonify({"success": False, "message": str(exc)}), 400
