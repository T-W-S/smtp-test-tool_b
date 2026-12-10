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

## Data flow
```mermaid
flowchart LR
 B[Browser] --> W[Flask / Gunicorn]
 W --> C[Configuration service]
 C --> D[(SQLite and credential key)]
 W --> S[SMTP service]
 S --> M[Mailpit or authorised relay]
 W --> A[Authentication diagnostics]
 A --> N[DNS resolver]
 W --> L[Application logs]
 M --> I[Mailpit inbox database]
```
The browser uses server-rendered Jinja templates and vanilla JavaScript. The application and Mailpit are separate containers on a Compose network. SMTP traffic leaves the application container only when a selected profile is used. DNS diagnostics query current records. Application data and Mailpit data have separate bind mounts. The local trust boundary is the LAN, not an application login.
