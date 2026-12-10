# Installation

> Development draft for v2.1. Production deployment is not yet approved.

## Development host (Do175)

Requires Docker Engine, Docker Compose 2.24.4 or later (for the override tag), Git and access to the private repository.

```bash
cd /home/capo/docker
git clone --branch refactor/v2.1 https://github.com/T-W-S/smtp-test-tool_b.git smtp-test-tool
cd smtp-test-tool
sudo install -d -m 700 -o 10001 -g 10001 data data/config data/logs
mkdir -p backups
sudo install -d -m 700 -o 10001 -g 10001 mailpit-data
docker compose -f docker-compose.yml -f compose.dev.yml config
docker compose -f docker-compose.yml -f compose.dev.yml up -d --build
docker compose -f docker-compose.yml -f compose.dev.yml ps
curl --fail http://localhost:5001/health_check
```

Use http://do175:5001 for the application and http://do175:8025 for Mailpit. A local Mailpit profile is seeded automatically unless an existing local profile is found. Use only synthetic test messages. Mailpit captures messages locally; no relay is configured.

The development web interfaces are intended for a trusted, restricted LAN only. Application authentication is not yet implemented. Do not expose these ports to the Internet.

## Integrated test inbox

Mailpit is included in the standard Compose stack. Open **Test Inbox** in the application navigation to launch Mailpit in a separate tab. The SMTP endpoint is internal to Docker (mailpit:1025); the inbox UI is published on port 8025 by default. Set MAILPIT_UI_PORT in the Compose .env file to change the host port, or MAILPIT_UI_URL to a trusted external inbox URL when using a reverse proxy. The default link uses the application's browser hostname and scheme.

Mailpit stores its database at ./mailpit-data/mailpit.db, mounted in the container at /data/mailpit.db, and retains up to 500 messages. It runs as UID/GID 10001, matching the ownership prepared above. The directory must exist and be writable by the Mailpit container. The automatic profile seed does not overwrite existing profiles; a deleted default profile may be recreated at startup. No outbound relay is configured. Restrict inbox access to trusted users because captured messages may contain sensitive content.

## Persistent storage

The application runs as UID/GID 10001 and uses ./data as a bind mount. Start with a fresh directory; do not copy the old plaintext credential database. Existing production data is untouched.

## Stop development services

```bash
docker compose -f docker-compose.yml -f compose.dev.yml down
```

The bind-mounted data remains on disk.
