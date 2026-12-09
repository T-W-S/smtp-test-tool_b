# Architecture

```mermaid
flowchart LR
  Browser --> Flask
  Flask --> SQLite
  Flask --> SMTP[SMTP service]
  SMTP --> Mailpit
  SMTP --> Remote[Remote SMTP]
  Flask --> DNS[DNS diagnostics]
  Browser --> Inbox[Mailpit UI]
```

Gunicorn serves Flask and Jinja templates; SQLAlchemy persists profiles, settings and history. Vanilla JavaScript handles interactive diagnostics. Mailpit is a separate Compose service. DNS and SMTP operations are synchronous.
