# Configuration

Version 2.1.0.

| Variable | Default | Purpose |
|---|---|---|
| SMTP_CONFIG_DIR | /data/config (Docker) | SQLite database and credential key |
| SMTP_LOG_DIR | /data/logs (Docker) | Application logs |
| LOG_LEVEL | INFO (Docker) | Logging verbosity |
| SESSION_SECRET | Random per application startup | Flask session signing |
| SESSION_COOKIE_SECURE | false | Enable only when served via HTTPS |
| SMTP_CREDENTIAL_KEY | Generated local key | Optional externally managed Fernet key |

SMTP_CREDENTIAL_KEY must be a valid Fernet key. The default key is stored in data/config/.credential-key with mode 0600. Keep the key and database together for recovery, and protect both from unauthorised access. The default key is not isolated from a compromise of the entire data directory.

The development Compose override publishes ports 5001 and 8025. Mailpit SMTP port 1025 is internal to the Docker network. Production uses port 5000.

See [Installation](INSTALL.md).

## Mailpit configuration

| Variable | Purpose |
|---|---|
| MAILPIT_SEED_PROFILE | Seed local profile at startup |
| MAILPIT_API_ENABLED | Enable inbox status polling |
| MAILPIT_UI_PORT | Published inbox port, default 8025 |
| MAILPIT_UI_URL | Optional explicit inbox link |

## Advanced settings

The settings screen controls the default sender, SMTP hostname, log level, SMTP traffic logging, message-content logging, retention and attachment budget. Retention is enforced on log reads/writes, not by a background scheduler. Attachment limits apply to the combined uploaded files; HTTP request overhead has a separate allowance. Enable message-content logging only for synthetic data. A blank password when editing an unchanged username preserves the stored password; changing the username without a password clears it.

## SMTP profile examples

| Profile | Host | Port | TLS |
|---|---|---|---|
| Local Mailpit | mailpit | 1025 | None |
| Submission | Your authorised relay | 587 | STARTTLS |
| Implicit TLS | Your authorised relay | 465 | Implicit TLS |

Never enable both TLS modes. Certificate verification should remain enabled for normal tests.
