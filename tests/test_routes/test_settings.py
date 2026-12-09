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
