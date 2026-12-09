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
docker compose -f docker-compose.yml -f compose.dev.yml config
docker compose -f docker-compose.yml -f compose.dev.yml up -d --build
docker compose -f docker-compose.yml -f compose.dev.yml ps
curl --fail http://localhost:5001/health_check
```

Use http://do175:5001 for the application and http://do175:8025 for Mailpit. Create a profile with server mailpit, port 1025, no TLS and no authentication. Use only synthetic test messages. Mailpit captures messages locally; no relay is configured.

The development web interfaces are intended for a trusted, restricted LAN only. Application authentication is not yet implemented. Do not expose these ports to the Internet.

## Persistent storage

The application runs as UID/GID 10001 and uses ./data as a bind mount. Start with a fresh directory; do not copy the old plaintext credential database. Existing production data is untouched.

## Stop development services

```bash
docker compose -f docker-compose.yml -f compose.dev.yml down
```

The bind-mounted data remains on disk.
