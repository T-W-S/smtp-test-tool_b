# Configuration

> Development draft.

| Variable | Default | Purpose |
|---|---|---|
| SMTP_CONFIG_DIR | /data/config (Docker) | SQLite database and credential key |
| SMTP_LOG_DIR | /data/logs (Docker) | Application logs |
| LOG_LEVEL | INFO (Docker) | Logging verbosity |
| SESSION_SECRET | Random per application startup | Flask session signing |
| SESSION_COOKIE_SECURE | false | Enable only when served via HTTPS |
| SMTP_CREDENTIAL_KEY | Generated local key | Optional externally managed Fernet key |

SMTP_CREDENTIAL_KEY must be a valid Fernet key. The default key is stored in data/config/.credential-key with mode 0600. Keep the key and database together for recovery, and protect both from unauthorised access. The default key is not isolated from a compromise of the entire data directory.

The development Compose override publishes ports 5001 and 8025. Mailpit SMTP port 1025 is internal to the Docker network. No production deployment changes are included.

See [Installation](INSTALL.md).
