"""Tests for the SMTPService class with mocked smtplib."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from smtp_tool.services.smtp_service import EICAR_STRING, SMTPService, _parse_capabilities




def test_parse_ehlo_multiline_bytes():
    response = b"smtp.example.com" + bytes([10]) + b"SIZE 10485760" + bytes([10]) + b"AUTH PLAIN LOGIN"
    assert _parse_capabilities(response) == [
        "smtp.example.com", "SIZE 10485760", "AUTH PLAIN LOGIN",
    ]


def test_parse_ehlo_list_of_bytes():
    assert _parse_capabilities([b"smtp.example.com", b"SIZE 10485760", b"AUTH PLAIN LOGIN"]) == [
        "smtp.example.com", "SIZE 10485760", "AUTH PLAIN LOGIN",
    ]


def test_parse_ehlo_non_utf8():
    assert _parse_capabilities(b"SMTP" + bytes([255])) == ["SMTP" + "\uFFFD"]


@pytest.fixture()
def smtp_service():
    return SMTPService()


# ========================================================================
# send_email
# ========================================================================


class TestSendEmail:
    """Test the send_email method with various configurations."""

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_send_email_success(self, mock_smtp_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()

        result = smtp_service.send_email(
            server="smtp.example.com",
            port=587,
            use_tls=False,
            use_ssl=False,
            username="",
            password="",
            sender="sender@example.com",
            recipients=["recipient@example.com"],
            subject="Test Subject",
            body="Test Body",
        )

        assert result["success"] is True
        assert "message_id" in result
        assert isinstance(result["smtp_log"], list)
        mock_smtp.sendmail.assert_called_once()

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_send_email_with_authentication(self, mock_smtp_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()
        mock_smtp.esmtp_features = {"auth": "PLAIN LOGIN"}

        result = smtp_service.send_email(
            server="smtp.example.com",
            port=587,
            use_tls=False,
            use_ssl=False,
            username="user",
            password="pass",
            sender="sender@example.com",
            recipients=["recipient@example.com"],
            subject="Auth Test",
            body="Body",
        )

        assert result["success"] is True
        mock_smtp.login.assert_called_once_with("user", "pass")

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_send_email_with_starttls(self, mock_smtp_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()
        mock_smtp.sock = MagicMock()
        mock_smtp.sock.cipher.return_value = ("TLS_AES_256", "TLSv1.3", 256)
        mock_smtp.sock.version.return_value = "TLSv1.3"
        mock_smtp.sock.getpeercert.return_value = None

        result = smtp_service.send_email(
            server="smtp.example.com",
            port=587,
            use_tls=True,
            use_ssl=False,
            username="",
            password="",
            sender="sender@example.com",
            recipients=["recipient@example.com"],
            subject="TLS Test",
            body="Body",
        )

        assert result["success"] is True
        mock_smtp.starttls.assert_called_once()

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP_SSL")
    def test_send_email_with_ssl(self, mock_smtp_ssl_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_ssl_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()
        mock_smtp.sock = MagicMock()
        mock_smtp.sock.cipher.return_value = ("TLS_AES_256", "TLSv1.3", 256)
        mock_smtp.sock.version.return_value = "TLSv1.3"
        mock_smtp.sock.getpeercert.return_value = None

        result = smtp_service.send_email(
            server="smtp.example.com",
            port=465,
            use_tls=False,
            use_ssl=True,
            username="",
            password="",
            sender="sender@example.com",
            recipients=["recipient@example.com"],
            subject="SSL Test",
            body="Body",
        )

        assert result["success"] is True
        mock_smtp_ssl_cls.assert_called_once()
        mock_smtp.sendmail.assert_called_once()

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_send_email_with_cc_bcc(self, mock_smtp_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()

        result = smtp_service.send_email(
            server="smtp.example.com",
            port=25,
            use_tls=False,
            use_ssl=False,
            username="",
            password="",
            sender="sender@example.com",
            recipients=["to@example.com"],
            cc=["cc@example.com"],
            bcc=["bcc@example.com"],
            subject="CC/BCC Test",
            body="Body",
        )

        assert result["success"] is True
        # All recipients (to + cc + bcc) should be passed to sendmail
        call_args = mock_smtp.sendmail.call_args
        all_recipients = call_args[0][1]
        assert "to@example.com" in all_recipients
        assert "cc@example.com" in all_recipients
        assert "bcc@example.com" in all_recipients

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_send_email_html_body(self, mock_smtp_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()

        result = smtp_service.send_email(
            server="smtp.example.com",
            port=25,
            use_tls=False,
            use_ssl=False,
            username="",
            password="",
            sender="sender@example.com",
            recipients=["recipient@example.com"],
            subject="HTML Test",
            body="<p>Hello</p>",
            body_type="html",
        )

        assert result["success"] is True

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_send_email_custom_headers(self, mock_smtp_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()

        result = smtp_service.send_email(
            server="smtp.example.com",
            port=25,
            use_tls=False,
            use_ssl=False,
            username="",
            password="",
            sender="sender@example.com",
            recipients=["recipient@example.com"],
            subject="Header Test",
            body="Body",
            custom_headers={"X-Custom": "value"},
        )

        assert result["success"] is True

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_send_email_failure(self, mock_smtp_cls, smtp_service):
        mock_smtp_cls.side_effect = ConnectionRefusedError("Connection refused")

        result = smtp_service.send_email(
            server="smtp.example.com",
            port=25,
            use_tls=False,
            use_ssl=False,
            username="",
            password="",
            sender="sender@example.com",
            recipients=["recipient@example.com"],
            subject="Fail Test",
            body="Body",
        )

        assert result["success"] is False
        assert "error" in result
        assert "Connection refused" in result["error"]

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_send_email_with_ehlo(self, mock_smtp_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()
        mock_smtp.esmtp_features = {"size": "10485760", "auth": "PLAIN"}

        result = smtp_service.send_email(
            server="smtp.example.com",
            port=25,
            use_tls=False,
            use_ssl=False,
            username="",
            password="",
            sender="sender@example.com",
            recipients=["recipient@example.com"],
            subject="EHLO Test",
            body="Body",
            ehlo_as="myhost.local",
        )

        assert result["success"] is True
        mock_smtp.ehlo.assert_called_with("myhost.local")


# ========================================================================
# test_connection
# ========================================================================


class TestTestConnection:
    """Test the test_connection method."""

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_connection_success(self, mock_smtp_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()
        mock_smtp.ehlo.return_value = (
            250,
            [b"smtp.example.com", b"SIZE 10485760", b"AUTH PLAIN LOGIN"],
        )

        result = smtp_service.test_connection(
            server="smtp.example.com",
            port=587,
            use_tls=False,
            use_ssl=False,
            username="",
            password="",
        )

        assert result["success"] is True
        assert result["message"] == "Connection successful"
        assert isinstance(result["capabilities"], list)

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_connection_failure(self, mock_smtp_cls, smtp_service):
        mock_smtp_cls.side_effect = ConnectionRefusedError("Connection refused")

        result = smtp_service.test_connection(
            server="smtp.example.com",
            port=587,
            use_tls=False,
            use_ssl=False,
            username="",
            password="",
        )

        assert result["success"] is False
        assert "error" in result
        assert "Connection refused" in result["error"]

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP_SSL")
    def test_connection_ssl(self, mock_smtp_ssl_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_ssl_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()
        mock_smtp.ehlo.return_value = (250, [b"OK"])

        result = smtp_service.test_connection(
            server="smtp.example.com",
            port=465,
            use_tls=False,
            use_ssl=True,
            username="",
            password="",
        )

        assert result["success"] is True
        mock_smtp_ssl_cls.assert_called_once()

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_connection_with_auth(self, mock_smtp_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()
        mock_smtp.ehlo.return_value = (250, [b"OK"])

        result = smtp_service.test_connection(
            server="smtp.example.com",
            port=587,
            use_tls=False,
            use_ssl=False,
            username="user",
            password="pass",
        )

        assert result["success"] is True
        mock_smtp.login.assert_called_once_with("user", "pass")

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_connection_with_starttls(self, mock_smtp_cls, smtp_service):
        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()
        mock_smtp.ehlo.return_value = (250, [b"OK"])

        result = smtp_service.test_connection(
            server="smtp.example.com",
            port=587,
            use_tls=True,
            use_ssl=False,
            username="",
            password="",
        )

        assert result["success"] is True
        mock_smtp.starttls.assert_called_once()


# ========================================================================
# Attachment helpers
# ========================================================================


class TestAttachmentHelpers:
    """Test EICAR, PDF, and SPF test email generation."""

    def test_create_eicar_attachment(self, smtp_service):
        filename, data = smtp_service.create_eicar_attachment()
        assert filename == "eicar.com"
        assert isinstance(data, bytes)
        assert data.decode("utf-8") == EICAR_STRING

    def test_create_pdf_attachment(self, smtp_service):
        filename, data = smtp_service.create_pdf_attachment()
        assert filename == "test.pdf"
        assert isinstance(data, bytes)
        assert data[:5] == b"%PDF-"

    def test_create_pdf_attachment_custom_filename(self, smtp_service):
        filename, data = smtp_service.create_pdf_attachment(filename="report.pdf")
        assert filename == "report.pdf"
        assert data[:5] == b"%PDF-"

    def test_create_pdf_attachment_malformed(self, smtp_service):
        filename, data = smtp_service.create_pdf_attachment(malformed=True)
        assert filename == "test.pdf"
        assert isinstance(data, bytes)
        assert b"intentionally malformed" in data

    def test_create_spf_test_email(self, smtp_service):
        result = smtp_service.create_spf_test_email("target@example.com")
        assert result["sender"] == "spf-test@example.com"
        assert result["recipients"] == ["target@example.com"]
        assert result["subject"] == "SPF Test Email"
        assert result["body_type"] == "plain"
        assert "SPF" in result["body"]
        assert "custom_headers" in result
        assert result["custom_headers"]["X-SMTP-Test"] == "SPF-Test"


@patch("smtp_tool.services.smtp_service.smtplib.SMTP")
def test_partial_recipient_acceptance(mock_smtp_cls, smtp_service):
    mock_smtp = mock_smtp_cls.return_value
    mock_smtp.sendmail.return_value = {"rejected@example.com": (550, b"Mailbox unavailable")}
    result = smtp_service.send_email(
        server="smtp.example.com", port=25, use_tls=False, use_ssl=False,
        username="", password="", sender="sender@example.com",
        recipients=["accepted@example.com", "rejected@example.com"],
        subject="Partial acceptance", body="Test",
    )
    assert result["success"] is False
    assert result["partial"] is True
    assert result["accepted_recipients"] == ["accepted@example.com"]
    assert result["rejected_recipients"] == {
        "rejected@example.com": {"code": 550, "response": "Mailbox unavailable"}
    }


@pytest.mark.parametrize("replies, expected_starttls", [
    ([(550, b"Greeting rejected")], False),
    ([(250, b"STARTTLS"), (550, b"Post-TLS greeting rejected")], True),
])
@patch("smtp_tool.services.smtp_service.smtplib.SMTP")
def test_connection_rejected_greeting_prevents_auth(mock_smtp_cls, replies, expected_starttls):
    smtp = mock_smtp_cls.return_value
    smtp.ehlo.side_effect = replies
    result = SMTPService().test_connection(
        server="smtp.example.com", port=587, use_tls=True, use_ssl=False,
        username="test-user", password="test-password",
    )
    assert result["success"] is False
    smtp.login.assert_not_called()
    assert smtp.starttls.called is expected_starttls


@pytest.mark.parametrize("bypass", [False, True])
def test_tls_diagnostics_verification_mode(bypass):
    from smtp_tool.services.smtp_service import _extract_tls_info
    sock = MagicMock()
    sock.cipher.return_value = ("TLS_AES_256_GCM_SHA384", "TLSv1.3", 256)
    sock.version.return_value = "TLSv1.3"
    sock.getpeercert.return_value = {}
    log = []
    _extract_tls_info(sock, log, "TLS connection", no_tls_verify=bypass)
    assert any(("DISABLED" if bypass else "Enabled") in line for line in log)
    assert any("TLSv1.3" in line for line in log)
    assert any("metadata unavailable" in line for line in log)


def test_transcript_real_debug_representation():
    from smtp_tool.services.smtp_service import _capture_smtp_log
    smtp = MagicMock()
    log = []
    _capture_smtp_log(smtp, log)
    debug = smtp._print_debug
    debug("send:", repr(b"ehlo client.example.com\r\n"))
    debug("reply:", b"250 OK\r\n")
    debug("send:", repr(b"AUTH PLAIN secret\r\n"))
    debug("send:", repr(b"data\r\n"))
    debug("reply: retcode (354); Msg: b'Go ahead'")
    debug("send:", repr(b"MAIL secret-body\r\n"))
    debug("send:", repr(b"quit\r\n"))
    joined = "\n".join(log)
    assert "CLIENT: ehlo client.example.com" in joined
    assert "SERVER: 250 OK" in joined
    assert "CLIENT: quit" in joined
    assert "secret" not in joined
    assert "message content omitted" in joined


def test_transcript_actual_smtplib_string_commands():
    import smtplib
    from io import BytesIO
    from smtp_tool.services.smtp_service import _capture_smtp_log
    smtp = smtplib.SMTP()
    smtp.sock = MagicMock()
    smtp.file = BytesIO(b"250 OK\r\n354 Continue\r\n250 Queued\r\n")
    smtp.set_debuglevel(1)
    log = []
    _capture_smtp_log(smtp, log)
    smtp.putcmd("mail", "FROM:<sender@example.com>")
    smtp.getreply()
    smtp.putcmd("data")
    smtp.getreply()
    smtp.send(b"MAIL private-body\r\n.\r\n")
    smtp.getreply()
    joined = "\n".join(log)
    assert "CLIENT: mail FROM:<sender@example.com>" in joined
    assert "SERVER: 250 OK" in joined
    assert "CLIENT: data" in joined
    assert "message content omitted" in joined
    assert "private-body" not in joined
