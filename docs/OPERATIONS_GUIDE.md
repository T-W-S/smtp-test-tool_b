# Operations guide

## Daily operation

Open the dashboard, confirm the inbox is available, select the intended SMTP profile and test connectivity before sending. Use Mailpit for local-only tests. SMTP acceptance is not proof of delivery; inspect the receiving system.

## Service management

From the production Compose directory:

```bash
docker compose ps
docker compose logs --tail=100 smtp-tool
docker compose logs --tail=100 mailpit
curl -fsS http://localhost:5000/health_check
curl -fsS http://localhost:5000/api/mailpit/status
```

For the development host append `-f docker-compose.yml -f compose.dev.yml` after `docker compose` and use port 5001. Restart only when necessary using `docker compose restart smtp-tool`. Stop with `docker compose stop`; do not delete volumes.

## Maintenance checklist

| Frequency | Task |
|---|---|
| Before tests | Verify target profile and recipient |
| Regularly | Review logs, disk space and backup availability |
| Before upgrades | Stop services, preserve data and image, verify checksums |
| After upgrades | Check health, local send, inbox and diagnostic results |

```bash
df -h .
docker system df
sudo du -sh data mailpit-data
```

Do not run indiscriminate Docker prune commands on shared hosts. See [backup](BACKUP_RESTORE.md), [troubleshooting](TROUBLESHOOTING.md) and [security](../SECURITY.md).
