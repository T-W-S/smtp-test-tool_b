# Changelog

## v2.1.0 — 2026-12-10

- Redesigned dashboard, collapsible navigation, themes and notifications.
- Added Mailpit, local profile, inbox status and persistent storage.
- Added independent SPF, DKIM and DMARC diagnostics and JSON reports.
- Replaced templates with test presets; removed Word/Excel active-content generators.
- Hardened credentials, uploads, SMTP timeouts, transcript sanitisation and container privileges.
- Added source checksums, browser and SMTP integration tests, dependency and container audits.
- Fixed saved-address draft resets, partial recipient acceptance and runtime settings.

- Added raw header paste, reported authentication summaries, routing candidates, contextual help and copyable header viewer.

The development host user acceptance completed. Production deployment pending.

## Compatibility notes for v2.1.0
- Fresh data required; legacy plaintext credential migration is not supported.
- Mailpit is included in the standard stack; its UI defaults to port 8025.
- Legacy template routes are retired; existing legacy storage is not automatically deleted.
- SMTP acceptance and independent authentication checks are distinct from delivery and receiver-reported verdicts.
