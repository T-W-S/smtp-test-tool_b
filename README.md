# SMTP Testing Tool

**Version 2.1.0 — release preparation.** A self-hosted SMTP testing dashboard for trusted local networks.

[![CI](https://github.com/T-W-S/smtp-test-tool_b/actions/workflows/baseline.yml/badge.svg)](https://github.com/T-W-S/smtp-test-tool_b/actions)

## What's new

Version 2.1.0 introduces a redesigned dashboard, integrated Mailpit inbox, independent email authentication diagnostics, encrypted profile credentials, sanitised SMTP transcripts and automated integrity/security checks. Legacy templates and active-content Office generators are retired.

## Application preview

![SMTP Testing Tool v2.1.0 dashboard](screenshots/dashboard.png)

## Quick start

Clone the repository and enter its directory. For production, select the published release tag once available.

```bash
sudo install -d -m 700 -o 10001 -g 10001 data data/config data/logs mailpit-data
sha256sum -c SHA256SUMS
docker compose -f docker-compose.yml -f compose.dev.yml up -d --build
```

Open http://localhost:5001 and Mailpit at http://localhost:8025. The default Compose configuration uses port 5000 instead. Published ports bind to all interfaces; restrict access to your trusted local network. No application login is provided.

## Features

- SMTP profiles, STARTTLS and implicit TLS, certificate diagnostics and sanitised transcripts.
- Plain text, HTML, EICAR, malformed PDF and SPF message presets; ordinary attachments.
- Local Mailpit inbox and persistent send history.
- SPF DNS and IP evaluation, DKIM DNS and EML verification, DMARC policy and alignment diagnostics, received-header inspection and JSON export.
- Collapsible sidebar and light/dark/system appearance.

SMTP acceptance does not prove final delivery. SPF presets do not guarantee a particular receiver verdict. Authentication diagnostics use current DNS and supplied identities; reported headers are untrusted.

## Typical workflow

1. Select the seeded Mailpit profile and test the connection.
2. Choose Plain Text, supply a synthetic recipient and review the generated message.
3. Send and inspect the acceptance result, then open Test Inbox to inspect the received message.
4. Review Logs for the SMTP conversation. Use Email Security for independent DNS and authentication checks.

## Documentation

- [INSTALL](docs/INSTALL.md)
- [USER GUIDE](docs/USER_GUIDE.md)
- [ADMINISTRATION](docs/ADMINISTRATION.md)
- [ARCHITECTURE](docs/ARCHITECTURE.md)
- [COMPONENTS](docs/COMPONENTS.md)
- [CONFIGURATION](docs/CONFIGURATION.md)
- [API REFERENCE](docs/API_REFERENCE.md)
- [DEVELOPMENT](docs/DEVELOPMENT.md)
- [OPERATIONS GUIDE](docs/OPERATIONS_GUIDE.md)
- [BACKUP RESTORE](docs/BACKUP_RESTORE.md)
- [TROUBLESHOOTING](docs/TROUBLESHOOTING.md)
- [UPGRADING](docs/UPGRADING.md)
- [RELEASE VALIDATION](docs/RELEASE_VALIDATION.md)
- [REPOSITORY HEALTH](docs/REPOSITORY_HEALTH.md)
- [VULNERABILITY ASSESSMENT](docs/VULNERABILITY_ASSESSMENT.md)
- [SMTP DIAGNOSTICS](docs/SMTP_DIAGNOSTICS.md)
- [EMAIL SECURITY TESTS](docs/EMAIL_SECURITY_TESTS.md)
- [DMARC STANDARDS](docs/DMARC_STANDARDS.md)
- [CHECKSUMS](docs/CHECKSUMS.md)
- [V2.1.0](docs/V2.1.0.md)

[Changelog](CHANGELOG.md) · [Security policy](SECURITY.md) · MIT license.
