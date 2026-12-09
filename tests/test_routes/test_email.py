"""Tests for email sending and connection testing routes."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from smtp_tool.services import config_service


class TestSendEmailRoute:
    """Test POST /send_email."""

    def _setup_profile(self, app, name="test-profile"):
        """Helper to create a profile in the DB."""
        with app.app_context():
            config_service.add_profile(
                {
                    "name": name,
                    "server": "smtp.example.com",
                    "port": 587,
                    "use_tls": True,
                    "use_ssl": False,
                    "no_tls_verify": False,
                    "username": "user",
                    "password": "pass",
                }
            )

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_send_email_success(self, mock_smtp_cls, client, app):
        self._setup_profile(app)

        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()
        mock_smtp.esmtp_features = {"auth": "PLAIN"}
        mock_smtp.sock = MagicMock()
        mock_smtp.sock.cipher.return_value = ("TLS_AES_256", "TLSv1.3", 256)
        mock_smtp.sock.version.return_value = "TLSv1.3"
        mock_smtp.sock.getpeercert.return_value = None

        response = client.post(
            "/send_email",
            data={
                "profile": "test-profile",
                "sender": "sender@example.com",
                "recipients": "recipient@example.com",
                "subject": "Test",
                "body": "Hello",
                "body_type": "plain",
            },
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True

    def test_send_email_invalid_profile(self, client):
        response = client.post(
            "/send_email",
            data={
                "profile": "nonexistent",
                "sender": "sender@example.com",
                "recipients": "recipient@example.com",
                "subject": "Test",
                "body": "Hello",
            },
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is False
        assert "not found" in data["message"]

    def test_send_email_invalid_address(self, client, app):
        self._setup_profile(app)

        response = client.post(
            "/send_email",
            data={
                "profile": "test-profile",
                "sender": "not-an-email",
                "recipients": "recipient@example.com",
                "subject": "Test",
                "body": "Hello",
            },
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is False
        assert "Invalid email" in data["message"]

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_send_email_smtp_failure(self, mock_smtp_cls, client, app):
        self._setup_profile(app)

        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()
        mock_smtp.esmtp_features = {"auth": "PLAIN"}
        mock_smtp.sock = MagicMock()
        mock_smtp.sock.cipher.return_value = ("TLS_AES_256", "TLSv1.3", 256)
        mock_smtp.sock.version.return_value = "TLSv1.3"
        mock_smtp.sock.getpeercert.return_value = None
        mock_smtp.sendmail.side_effect = Exception("SMTP error")

        response = client.post(
            "/send_email",
            data={
                "profile": "test-profile",
                "sender": "sender@example.com",
                "recipients": "recipient@example.com",
                "subject": "Fail Test",
                "body": "Hello",
            },
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is False


class TestTestConnectionRoute:
    """Test POST /test_connection."""

    def _setup_profile(self, app, name="test-profile"):
        with app.app_context():
            config_service.add_profile(
                {
                    "name": name,
                    "server": "smtp.example.com",
                    "port": 587,
                    "use_tls": False,
                    "use_ssl": False,
                    "no_tls_verify": False,
                    "username": "",
                    "password": "",
                }
            )

    @patch("smtp_tool.services.smtp_service.smtplib.SMTP")
    def test_connection_success(self, mock_smtp_cls, client, app):
        self._setup_profile(app)

        mock_smtp = MagicMock()
        mock_smtp.sendmail.return_value = {}
        mock_smtp_cls.return_value = mock_smtp
        mock_smtp._print_debug = MagicMock()
        mock_smtp.ehlo.return_value = (250, [b"OK"])

        response = client.post(
            "/test_connection",
            data={"profile": "test-profile"},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True

    def test_connection_missing_profile(self, client):
        response = client.post(
            "/test_connection",
            data={"profile": "nonexistent"},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is False


class TestGetTestData:
    """Test GET /get_test_data."""

    def test_get_test_data_spf(self, client):
        response = client.get("/get_test_data?test_type=spf&recipient=test@example.com&sender=spf-test@example.com")
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert data["test_data"]["sender"] == "spf-test@example.com"

    def test_get_test_data_eicar(self, client):
        response = client.get("/get_test_data?test_type=eicar")
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert "EICAR" in data["test_data"]["subject"]

    def test_get_test_data_malformed_pdf(self, client):
        response = client.get("/get_test_data?test_type=pdf-malformed")
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True
        assert data["test_data"]["special_attachment"]["type"] == "pdf"

    def test_get_test_data_unknown_type(self, client):
        response = client.get("/get_test_data?test_type=unknown")
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is False


def test_attachment_size_limit(client, app, monkeypatch):
    from io import BytesIO
    TestSendEmailRoute()._setup_profile(app)
    original = config_service.get_settings
    monkeypatch.setattr(config_service, "get_settings", lambda: {**original(), "max_attachment_size_mb": 1})
    with patch.object(app.extensions["smtp_service"], "send_email") as send:
        response = client.post("/send_email", data={
            "profile": "test-profile", "sender": "sender@example.com",
            "recipients": "recipient@example.com", "subject": "Oversize",
            "attachments": (BytesIO(b"x" * (1024 * 1024 + 1)), "large.txt"),
        })
        assert response.get_json()["success"] is False
        assert "size limit" in response.get_json()["message"]
        send.assert_not_called()


@pytest.mark.parametrize("preset,body_type", [("plain", "plain"), ("html", "html")])
def test_standard_presets(client, preset, body_type):
    result = client.get("/get_test_data", query_string={"test_type": preset, "recipient": "recipient@example.com"}).get_json()
    assert result["success"]
    data = result["test_data"]
    assert data["body_type"] == body_type
    assert data["subject"]
    assert data["body"]
    assert data["recipients"] == ["recipient@example.com"]
    assert "special_attachment" not in data


def test_spf_custom_sender(client):
    result = client.get("/get_test_data", query_string={"test_type": "spf", "sender": "probe@example.net", "recipient": "recipient@example.com"}).get_json()
    assert result["success"]
    assert result["test_data"]["sender"] == "probe@example.net"


def test_spf_default_sender(client):
    result = client.get("/get_test_data?test_type=spf").get_json()
    assert result["success"]
    assert result["test_data"]["sender"] == "spf-test@example.com"


def test_spf_invalid_sender(client):
    result = client.get("/get_test_data?test_type=spf&sender=invalid").get_json()
    assert not result["success"]
