from __future__ import annotations

import ast
import logging
import mimetypes
import smtplib
import socket
import ssl
import time
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate, make_msgid
from io import BytesIO
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

logger = logging.getLogger(__name__)

DEFAULT_SMTP_TIMEOUT = 30
DEFAULT_SMTP_PORT = 25
DEFAULT_SSL_PORT = 465
DEFAULT_SUBMISSION_PORT = 587

EICAR_STRING = "X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"

def _setup_file_logging() -> None:
    log_dir = Path(
        __import__("os").environ.get("SMTP_LOG_DIR", ".")
    )
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "smtp_tool.log"

    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    )
    logger.addHandler(file_handler)


_setup_file_logging()


def _capture_smtp_log(
    smtp_instance: smtplib.SMTP | smtplib.SMTP_SSL,
    smtp_log: list[str],
    prefix: str = "",
) -> None:
    started = time.monotonic()
    awaiting_data = False

    def custom_debug(*args: object) -> None:
        nonlocal awaiting_data
        if not args:
            return
        label = str(args[0])
        stamp = f"{prefix}[+{(time.monotonic() - started)*1000:.1f} ms]"
        if label == "send:":
            payload = args[1] if len(args) > 1 else b""
            if awaiting_data:
                awaiting_data = False
                smtp_log.append(f"{stamp} CLIENT: [message content omitted]")
                return
            if isinstance(payload, str) and len(payload) <= 8192:
                try:
                    payload = ast.literal_eval(payload)
                except (ValueError, SyntaxError):
                    payload = b""
            if isinstance(payload, (bytes, str)):
                command = (payload.decode("utf-8", errors="replace") if isinstance(payload, bytes) else payload).rstrip("\r\n")
                verb = command.split(" ", 1)[0].upper()
                if verb in {"EHLO", "HELO", "MAIL", "RCPT", "DATA", "RSET", "NOOP", "QUIT", "STARTTLS"} and "\n" not in command and "\r" not in command:
                    smtp_log.append(f"{stamp} CLIENT: {command}")
                    return
            smtp_log.append(f"{stamp} CLIENT: [redacted]")
        elif label == "reply:":
            parts = []
            for arg in args[1:]:
                if isinstance(arg, str) and len(arg) <= 8192:
                    try:
                        decoded = ast.literal_eval(arg)
                        if isinstance(decoded, (bytes, str)):
                            arg = decoded
                    except (ValueError, SyntaxError):
                        pass
                if isinstance(arg, bytes):
                    parts.append(arg.decode("utf-8", errors="replace").rstrip("\r\n"))
                else:
                    parts.append(str(arg))
            smtp_log.append(f"{stamp} SERVER: " + " ".join(parts))
        elif label.startswith("reply: retcode ("):
            # smtplib emits this summary after the individual reply lines.
            awaiting_data = label.startswith("reply: retcode (354)")

    smtp_instance._print_debug = custom_debug  # type: ignore[attr-defined]


def _login_private(smtp: smtplib.SMTP, username: str, password: str) -> None:
    # Suppress both client and server AUTH exchanges, including challenges.
    smtp.set_debuglevel(0)
    try:
        smtp.login(username, password)
    except smtplib.SMTPAuthenticationError as exc:
        raise smtplib.SMTPAuthenticationError(exc.smtp_code, b"Authentication failed") from None
    finally:
        smtp.set_debuglevel(1)


def _extract_tls_info(
    sock: ssl.SSLSocket,
    smtp_log: list[str],
    header: str,
    no_tls_verify: bool = False,
) -> None:
    if not (hasattr(sock, "cipher") and callable(sock.cipher)):
        return

    cipher_info = sock.cipher()
    if not cipher_info:
        return

    tls_protocol = sock.version() if hasattr(sock, "version") else "Unknown"
    cipher_name = cipher_info[0] if cipher_info else "Unknown"
    cipher_version = cipher_info[1] if len(cipher_info) > 1 else "Unknown"
    cipher_bits = cipher_info[2] if len(cipher_info) > 2 else "Unknown"

    smtp_log.append(f"{header}:")
    smtp_log.append("  - Certificate verification: " + ("DISABLED (unverified peer)" if no_tls_verify else "Enabled"))
    smtp_log.append(f"  - Protocol: {tls_protocol}")
    smtp_log.append(f"  - Cipher: {cipher_name}")
    smtp_log.append(f"  - Version: {cipher_version}")
    smtp_log.append(f"  - Bits: {cipher_bits}")

    if hasattr(sock, "getpeercert"):
        cert = sock.getpeercert()
        if cert:
            subject = dict(x[0] for x in cert.get("subject", []))
            issuer = dict(x[0] for x in cert.get("issuer", []))
            smtp_log.append(
                f"  - Server Certificate: {subject.get('commonName', 'Unknown')}"
            )
            smtp_log.append(
                f"  - Issuer: {issuer.get('commonName', 'Unknown')}"
            )
            if "notAfter" in cert:
                smtp_log.append(f"  - Expires: {cert['notAfter']}")
            if "notBefore" in cert:
                smtp_log.append(f"  - Valid from: {cert['notBefore']}")
            names = [value for kind, value in cert.get("subjectAltName", []) if kind in {"DNS", "IP Address"}]
            if names:
                smtp_log.append("  - Subject alternative names: " + ", ".join(names))
        else:
            smtp_log.append("  - Verified certificate metadata unavailable")


def _create_ssl_context(no_tls_verify: bool) -> ssl.SSLContext:
    context = ssl.create_default_context()
    if no_tls_verify:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    return context


def _parse_capabilities(response: bytes | str | list[bytes | str]) -> list[str]:
    """Parse smtplib EHLO response bytes, plus line lists used by test doubles."""
    if isinstance(response, (bytes, str)):
        chunks = [response]
    else:
        chunks = response

    lines: list[str] = []
    for chunk in chunks:
        if isinstance(chunk, bytes):
            chunk = chunk.decode("utf-8", errors="replace")
        lines.extend(line.strip() for line in chunk.splitlines() if line.strip())
    return lines


class SMTPService:
    def __init__(self) -> None:
        self.eicar_string = EICAR_STRING

    def send_email(
        self,
        server: str,
        port: int,
        use_tls: bool,
        use_ssl: bool,
        username: str,
        password: str,
        sender: str,
        recipients: list[str],
        cc: list[str] | None = None,
        bcc: list[str] | None = None,
        subject: str = "",
        body: str = "",
        body_type: str = "plain",
        attachments: list[str] | None = None,
        custom_headers: dict[str, str] | None = None,
        hostname: str | None = None,
        ehlo_as: str | None = None,
        helo_as: str | None = None,
        mail_options: list[str] | None = None,
        no_tls_verify: bool = False,
    ) -> dict[str, object]:
        smtp_log: list[str] = []
        start_time = time.time()
        smtp_log.append(
            f"Email Sending Started: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(start_time))}"
        )

        try:
            cc = cc or []
            bcc = bcc or []
            attachments = attachments or []
            custom_headers = custom_headers or {}
            mail_options = mail_options or []

            msg = MIMEMultipart()
            msg["From"] = sender
            msg["To"] = ", ".join(recipients)
            if cc:
                msg["Cc"] = ", ".join(cc)
            msg["Subject"] = subject
            msg["Date"] = formatdate(localtime=True)
            msg["Message-ID"] = make_msgid(domain=hostname or socket.getfqdn())

            logger.info("Email has %d custom headers to process", len(custom_headers))

            for header_name, header_value in custom_headers.items():
                try:
                    msg[header_name] = header_value
                    logger.info("Added custom header: %s", header_name)
                except Exception as exc:
                    logger.warning("Failed to add custom header %s: %s", header_name, exc)

            if body_type == "html":
                if not body.strip().startswith("<!DOCTYPE") and not body.strip().startswith("<html"):
                    body = (
                        "<!DOCTYPE html>\n"
                        "<html>\n"
                        "<head>\n"
                        '  <meta charset="UTF-8">\n'
                        "</head>\n"
                        "<body>\n"
                        f"  {body}\n"
                        "</body>\n"
                        "</html>"
                    )
                logger.info("Sending email with HTML body type, length: %d", len(body))

            msg.attach(MIMEText(body, body_type))

            for attachment_path_str in attachments:
                attachment_path = Path(attachment_path_str)
                if attachment_path.exists():
                    attachment_data = attachment_path.read_bytes()
                    attachment_filename = attachment_path.name
                    content_type, encoding = mimetypes.guess_type(str(attachment_path))
                    if content_type is None or encoding is not None:
                        content_type = "application/octet-stream"

                    _maintype, subtype = content_type.split("/", 1)
                    attachment = MIMEApplication(attachment_data, subtype)
                    attachment.add_header(
                        "Content-Disposition", "attachment", filename=attachment_filename
                    )
                    msg.attach(attachment)

            smtp_log.append("Connection Info:")
            smtp_log.append(f"  - Server: {server}:{port}")
            smtp_log.append(f"  - SSL: {'Yes' if use_ssl else 'No'}")
            smtp_log.append(f"  - STARTTLS: {'Yes' if use_tls and not use_ssl else 'No'}")
            smtp_log.append(f"  - Local Hostname: {hostname or 'Default'}")
            if no_tls_verify and (use_tls or use_ssl):
                smtp_log.append("  - TLS Verification: Disabled")
            elif use_tls or use_ssl:
                smtp_log.append("  - TLS Verification: Enabled")

            if use_ssl:
                context = _create_ssl_context(no_tls_verify)
                smtp = smtplib.SMTP_SSL(server, port, local_hostname=hostname, context=context, timeout=DEFAULT_SMTP_TIMEOUT)
            else:
                smtp = smtplib.SMTP(server, port, local_hostname=hostname, timeout=DEFAULT_SMTP_TIMEOUT)

            with smtp:
                if use_ssl:
                    try:
                        _extract_tls_info(smtp.sock, smtp_log, "SSL/TLS Connection Details", no_tls_verify=no_tls_verify)  # type: ignore[arg-type]
                    except Exception as exc:
                        smtp_log.append(f"SSL Info: {exc}")

                smtp.set_debuglevel(1)
                _capture_smtp_log(smtp, smtp_log)

                if ehlo_as:
                    smtp.ehlo(ehlo_as)
                    if hasattr(smtp, "esmtp_features") and smtp.esmtp_features:
                        smtp_log.append("Server Capabilities:")
                        for feature, params in smtp.esmtp_features.items():
                            if params:
                                smtp_log.append(f"  - {feature}: {params}")
                            else:
                                smtp_log.append(f"  - {feature}")
                elif helo_as:
                    smtp.helo(helo_as)

                if use_tls and not use_ssl:
                    context = _create_ssl_context(no_tls_verify)
                    smtp.starttls(context=context)

                    try:
                        _extract_tls_info(smtp.sock, smtp_log, "TLS Connection Established", no_tls_verify=no_tls_verify)  # type: ignore[arg-type]
                    except Exception as exc:
                        smtp_log.append(
                            f"TLS Info: Could not retrieve detailed TLS information: {exc}"
                        )

                    # Re-EHLO after STARTTLS per RFC 3207
                    if ehlo_as:
                        smtp.ehlo(ehlo_as)

                if username and password:
                    if hasattr(smtp, "esmtp_features") and "auth" in smtp.esmtp_features:
                        auth_methods = smtp.esmtp_features["auth"]
                        smtp_log.append("Authentication Info:")
                        smtp_log.append(f"  - Methods Available: {auth_methods}")
                        smtp_log.append("  - Credentials: [redacted]")

                    _login_private(smtp, username, password)
                    smtp_log.append("  - Status: Authentication successful")

                all_recipients = recipients + cc + bcc
                refused = smtp.sendmail(sender, all_recipients, msg.as_string(), mail_options=mail_options)
                if refused:
                    rejected = {
                        address: {
                            "code": code,
                            "response": response.decode("utf-8", errors="replace") if isinstance(response, bytes) else str(response),
                        }
                        for address, (code, response) in refused.items()
                    }
                    accepted = [address for address in all_recipients if address not in rejected]
                    smtp_log.append(f"Partial SMTP acceptance: {len(accepted)} accepted, {len(rejected)} rejected")
                    return {
                        "success": False,
                        "partial": True,
                        "error": f"Partial SMTP acceptance: {len(accepted)} accepted, {len(rejected)} rejected. Do not resend to accepted recipients.",
                        "accepted_recipients": accepted,
                        "rejected_recipients": rejected,
                        "message_id": msg["Message-ID"],
                        "smtp_log": smtp_log,
                    }

            end_time = time.time()
            duration = end_time - start_time
            smtp_log.append(
                f"Email Sending Completed: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(end_time))}"
            )
            smtp_log.append(f"Total Duration: {duration:.2f} seconds")

            logger.info("Email sent successfully to %s", ", ".join(recipients))
            return {
                "success": True,
                "smtp_log": smtp_log,
                "message_id": msg["Message-ID"],
            }

        except Exception as exc:
            logger.exception("Failed to send email: %s", exc)
            return {
                "success": False,
                "error": str(exc),
                "smtp_log": smtp_log,
            }

    def test_connection(
        self,
        server: str,
        port: int,
        use_tls: bool,
        use_ssl: bool,
        username: str,
        password: str,
        hostname: str | None = None,
        ehlo_as: str | None = None,
        helo_as: str | None = None,
        no_tls_verify: bool = False,
    ) -> dict[str, object]:
        smtp_log: list[str] = []

        try:
            if use_ssl:
                context = _create_ssl_context(no_tls_verify)
                smtp = smtplib.SMTP_SSL(server, port, local_hostname=hostname, context=context, timeout=DEFAULT_SMTP_TIMEOUT)
            else:
                smtp = smtplib.SMTP(server, port, local_hostname=hostname, timeout=DEFAULT_SMTP_TIMEOUT)

            with smtp:
                smtp.set_debuglevel(1)
                _capture_smtp_log(smtp, smtp_log)

                if ehlo_as:
                    server_info = smtp.ehlo(ehlo_as)
                elif helo_as:
                    server_info = smtp.helo(helo_as)
                    try:
                        server_info = smtp.ehlo()
                    except Exception:
                        pass
                else:
                    server_info = smtp.ehlo()

                code, response = server_info
                if code != 250:
                    raise smtplib.SMTPHeloError(code, response)

                if use_tls and not use_ssl:
                    context = _create_ssl_context(no_tls_verify)
                    smtp.starttls(context=context)
                    if ehlo_as:
                        server_info = smtp.ehlo(ehlo_as)
                    else:
                        server_info = smtp.ehlo()

                code, response = server_info
                if code != 250:
                    raise smtplib.SMTPHeloError(code, response)

                if username and password:
                    _login_private(smtp, username, password)

                capabilities = _parse_capabilities(response)
                if use_ssl or use_tls:
                    _extract_tls_info(smtp.sock, smtp_log, "TLS connection", no_tls_verify=no_tls_verify)

            logger.info("Successfully connected to SMTP server %s:%d", server, port)
            return {
                "success": True,
                "message": "Connection successful",
                "capabilities": capabilities,
                "smtp_log": smtp_log,
            }

        except Exception as exc:
            logger.exception("Failed to connect to SMTP server: %s", exc)
            return {
                "success": False,
                "error": str(exc),
                "smtp_log": smtp_log,
            }

    def create_eicar_attachment(self) -> tuple[str, bytes]:
        filename = "eicar.com"
        return filename, self.eicar_string.encode("utf-8")

    def create_pdf_attachment(
        self,
        filename: str = "test.pdf",
        malformed: bool = False,
    ) -> tuple[str, bytes]:
        buffer = BytesIO()

        if malformed:
            buffer.write(b"%PDF-1.7\n")
            buffer.write(b"1 0 obj\n<</Type/Catalog/Pages 2 0 R>>\nendobj\n")
            buffer.write(b"2 0 obj\n<</Type/Pages/Kids[]/Count 0>>\nendobj\n")
            buffer.write(b"This PDF is intentionally malformed for testing")
        else:
            pdf = canvas.Canvas(buffer, pagesize=letter)
            pdf.drawString(100, 750, "Test PDF Document")
            pdf.drawString(100, 700, "Generated for SMTP Testing")

            pdf.save()

        buffer.seek(0)
        return filename, buffer.getvalue()

    def create_spf_test_email(self, recipient: str, sender: str = "spf-test@example.com") -> dict[str, object]:
        return {
            "sender": sender,
            "recipients": [recipient],
            "subject": "SPF Test Email",
            "body": "SPF test message. Inspect the receiving server's Authentication-Results. SPF depends on the connecting IP and envelope sender domain; no outcome is assumed.",
            "body_type": "plain",
            "custom_headers": {"X-SMTP-Test": "SPF-Test"},
        }
