from smtp_tool.models import Profile, db
from smtp_tool.services.credentials import load_key


def test_password_encrypted_at_rest(app):
    with app.app_context():
        profile = Profile(name="encrypted", server="localhost", port=25,
                          use_tls=False, use_ssl=False, username="test",
                          password="example-secret")
        db.session.add(profile)
        db.session.commit()
        stored = db.session.execute(db.text("SELECT password FROM profiles WHERE name = 'encrypted'")).scalar_one()
        assert stored != "example-secret"
        assert profile.password == "example-secret"


def test_key_persists(tmp_path, monkeypatch):
    monkeypatch.delenv("SMTP_CREDENTIAL_KEY", raising=False)
    first = load_key(tmp_path)
    second = load_key(tmp_path)
    assert second.decrypt(first.encrypt(b"test")) == b"test"
    assert (tmp_path / ".credential-key").stat().st_mode & 0o777 == 0o600
