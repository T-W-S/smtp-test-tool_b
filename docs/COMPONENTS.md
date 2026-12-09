# Components

- blueprints: email, profiles, settings, addresses and logs routes.
- services: SMTP transport, configuration, credentials, DNS, authentication and DMARC discovery.
- models: SQLAlchemy storage.
- templates/static: dashboard, diagnostics and local vendor assets.
- tools/checksums.py: tracked source integrity manifest.
- tests: Python, browser and real Mailpit integration.

Legacy template storage remains dormant for compatibility; web template routes are retired.
