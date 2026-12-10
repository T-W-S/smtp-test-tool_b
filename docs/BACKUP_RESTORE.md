# Backup and restore

Stop the stack before copying the data and mailpit-data directories to a protected backup location. Include hidden files, particularly data/config/.credential-key. If an external credential key is configured, preserve it separately. Restore into an empty test location first, preserve UID/GID 10001 and permissions, then start and validate profiles and inbox. Never overwrite a live database. Production data migration is outside this release plan.
