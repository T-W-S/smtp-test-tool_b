# Backup and restore

## What to preserve

Back up the entire application data directory, including the SQLite database and hidden `.credential-key`, Mailpit data, Compose files and any local environment configuration. If an external credential key is used, preserve it separately and securely. A database without its matching key cannot recover encrypted profile passwords.

## Cold backup

Run from the correct project directory. The archive contains sensitive data; keep it private.

```bash
docker compose stop
umask 077
mkdir -p backups
archive="backups/smtp-$(date +%Y%m%d-%H%M%S).tar.gz"
sudo tar -czf "$archive" data mailpit-data
sudo chmod 600 "$archive"
sudo sha256sum "$archive" | sudo tee "$archive.sha256" >/dev/null
docker compose start
```

Preserve local `.env` and the exact Git revision separately. For development use the same Compose override for stop/start.

## Restore

Verify the archive with `sudo sha256sum -c <archive>.sha256`. Stop the matching release stack. Extract into a separate empty staging directory, inspect the contents and permissions, and move the existing directories aside before restoring. Never overlay an active SQLite database. Preserve UID/GID 10001 and key mode 0600. Start the stack, verify health, test a stored profile and check the inbox. Retain the previous directories until recovery is confirmed.

## Legacy release

Do not restore a v2.0 plaintext credential database into v2.1.0. Restore it only with its original application version and configuration.
