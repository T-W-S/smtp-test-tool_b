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

## Examples
```bash
curl -fsS http://localhost:5000/health_check
curl -fsS http://localhost:5000/api/mailpit/status
curl -G http://localhost:5000/api/email-security/dns --data-urlencode type=dkim --data-urlencode domain=example.com --data-urlencode selector=test
curl -X POST http://localhost:5000/api/email-security/spf -H 'Content-Type: application/json' -d '{"ip":"192.0.2.10","sender":"bounce@example.com","helo":"mail.example.com"}'
curl -F message=@sample.eml http://localhost:5000/api/email-security/dkim
curl -F message=@sample.eml http://localhost:5000/api/email-security/headers
curl -F message=@sample.eml http://localhost:5000/api/email-security/analyze
```
Use port 5001 on the development host. DNS types are spf, dkim and dmarc; DKIM requires a selector. Alignment inputs include from_domain, spf_domain, dkim_domain, spf_pass, dkim_pass, aspf and adkim. Pass flags must be JSON booleans. A successful API operation does not necessarily mean authentication passed. No application authentication is provided; restrict API access to trusted networks.
