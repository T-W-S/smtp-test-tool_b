# API reference

| Method | Path | Purpose |
|---|---|---|
| GET | /health_check | Health |
| GET | /api/mailpit/status | Inbox status |
| GET | /get_test_data | Test preset (test_type, sender, recipient) |
| POST | /send_email | Form or multipart message submission |
| POST | /update_settings | Form settings |
| GET | /api/email-security/dns | DNS diagnostics |
| POST | /api/email-security/spf | JSON ip, sender, helo |
| POST | /api/email-security/alignment | JSON domains, authentication booleans and alignment modes |
| POST | /api/email-security/dkim | Multipart message |
| POST | /api/email-security/headers | Multipart message |
| POST | /api/email-security/analyze | Multipart message and optional SMTP identity |

Diagnostic EML limit: 2 MiB. Inspect response success and verdict separately. This is a core endpoint reference, not an exhaustive schema contract.
