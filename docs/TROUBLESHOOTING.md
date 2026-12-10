# Troubleshooting

- Startup failure: check bind mount existence, ownership and docker compose logs.
- SMTP timeout: check DNS, route, port and TLS mode.
- Certificate error: inspect hostname, validity and trust chain.
- Partial acceptance: inspect rejected recipients; avoid duplicate sends.
- SPF/DKIM/DMARC uncertainty: inspect DNS errors, original EML and supplied SMTP identities.
- Security CI failure: inspect the audit artifacts and vulnerability assessment.

## Diagnostic matrix
| Symptom | Check | Action |
|---|---|---|
| Container fails to start | docker compose logs smtp-tool | Check mount ownership and port conflicts |
| Inbox unavailable | docker compose logs mailpit | Check mailpit-data ownership and service status |
| SMTP timeout | Host, port, DNS and network | Verify authorised relay connectivity |
| TLS failure | TLS mode and certificate | Correct hostname or trust configuration |
| Partial acceptance | Recipient responses | Retry only rejected recipients when appropriate |
| DKIM fails | Original EML and selector | Check message modification and current DNS |
| SPF fails | Connecting IP and envelope sender | Verify the actual SMTP identity |
| DMARC indeterminate | DNS and authentication inputs | Resolve missing evidence |
| Copy fails on HTTP | Clipboard permission | Select and copy manually |

```bash
docker compose ps
docker compose logs --tail=100 smtp-tool
docker compose logs --tail=100 mailpit
curl -fsS http://localhost:5000/health_check
```
The development host uses the development override and port 5001. Avoid deleting data to resolve a startup error.
