# Troubleshooting

- Startup failure: check bind mount existence, ownership and docker compose logs.
- SMTP timeout: check DNS, route, port and TLS mode.
- Certificate error: inspect hostname, validity and trust chain.
- Partial acceptance: inspect rejected recipients; avoid duplicate sends.
- SPF/DKIM/DMARC uncertainty: inspect DNS errors, original EML and supplied SMTP identities.
- Security CI failure: inspect the audit artifacts and vulnerability assessment.
