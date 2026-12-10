# Components

- blueprints: email, profiles, settings, addresses and logs routes.
- services: SMTP transport, configuration, credentials, DNS, authentication and DMARC discovery.
- models: SQLAlchemy storage.
- templates/static: dashboard, diagnostics and local vendor assets.
- tools/checksums.py: tracked source integrity manifest.
- tests: Python, browser and real Mailpit integration.

Legacy template storage remains dormant for compatibility; web template routes are retired.

## Component inventory
| Component | Responsibility |
|---|---|
| src/smtp_tool/__init__.py | Application factory, settings, health |
| blueprints/email.py | Message submission and diagnostics |
| blueprints/settings.py | Runtime settings |
| services/smtp_service.py | SMTP sessions and transcript capture |
| services/config_service.py | Persistent settings, profiles and logs |
| services/auth_diagnostics.py | SPF, DKIM, alignment and EML analysis |
| services/dns_diagnostics.py | DNS record inspection |
| services/dmarc_discovery.py | DMARC discovery |
| templates and static | Jinja, Bootstrap and browser interactions |
| tools/checksums.py | Source integrity manifest |

Python 3.12, Flask, SQLAlchemy, SQLite and Gunicorn provide the application runtime. dnspython, pyspf, dkimpy and tldextract support diagnostics; cryptography protects stored credentials. Mailpit provides the local SMTP sink.
