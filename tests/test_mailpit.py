from smtp_tool.services import config_service


def test_mailpit_profile_seed_is_idempotent(app):
    with app.app_context():
        config_service.init_mailpit_profile()
        config_service.init_mailpit_profile()
        profiles = config_service.get_profiles()
        assert len([p for p in profiles.values() if p["server"] == "mailpit"]) == 1
        assert profiles["Mailpit - Local Inbox"]["port"] == 1025
        assert profiles["Mailpit - Local Inbox"]["use_tls"] is False


def test_mailpit_seed_preserves_existing_profile(app):
    with app.app_context():
        assert config_service.add_profile({
            "name": "My inbox", "server": "mailpit", "port": 1025,
            "use_tls": False, "use_ssl": False, "username": "", "password": "",
        })
        config_service.init_mailpit_profile()
        assert "Mailpit - Local Inbox" not in config_service.get_profiles()


def test_mailpit_status_disabled(client):
    assert client.get("/api/mailpit/status").get_json()["enabled"] is False


def test_mailpit_status_counts(app, client, monkeypatch):
    import io
    app.config["MAILPIT_API_ENABLED"] = True
    monkeypatch.setattr("smtp_tool.urlopen", lambda *args, **kwargs: io.BytesIO(b'{"total": 3, "unread": 2}'))
    assert client.get("/api/mailpit/status").get_json() == {
        "available": True, "enabled": True, "total": 3, "unread": 2,
    }


def test_mailpit_status_unavailable(app, client, monkeypatch):
    app.config["MAILPIT_API_ENABLED"] = True
    def unavailable(*args, **kwargs):
        raise OSError("offline")
    monkeypatch.setattr("smtp_tool.urlopen", unavailable)
    response = client.get("/api/mailpit/status")
    assert response.status_code == 503
    assert response.get_json()["available"] is False
