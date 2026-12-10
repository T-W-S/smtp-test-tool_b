# Administration

Manage SMTP profiles in Settings and runtime preferences in Advanced Settings. Use STARTTLS or implicit TLS, not both. Keep certificate verification enabled unless deliberately testing failure scenarios. Protect bind mounts with UID/GID 10001 and mode 700. Restrict published ports at the host firewall. No application login is provided.

## Profile lifecycle
Create a profile with host, port and optional credentials. Choose STARTTLS or implicit TLS, not both. Test the connection before saving or sending. When editing a profile, a blank password preserves the existing password if the username is unchanged. Deleting a profile does not delete historic messages.

## Routine maintenance
Review retention, attachment limits and logging options. Keep message content logging disabled unless needed. Inspect disk usage and back up both persistent directories. Restrict access to both web interfaces; there is no built-in login. See [configuration](CONFIGURATION.md) and [backup](BACKUP_RESTORE.md).
