# Deployment

| Environment | Host | Application port | Compose files |
|---|---|---|---|
| Development | the development host | 5001 | docker-compose.yml + compose.dev.yml |
| Production | the production host | 5000 | docker-compose.yml |

Mailpit UI defaults to 8025 on each host; SMTP is internal at mailpit:1025. Both deployments require restricted LAN access because no application login is provided.

## Release gates

1. Verify CI and development acceptance.
2. Verify the release tag and checksums.
3. Preserve the old production checkout, image and data.
4. Deploy fresh bind mounts using [INSTALL](docs/INSTALL.md).
5. Complete [release validation](docs/RELEASE_VALIDATION.md) and record production results.

See [UPGRADING](docs/UPGRADING.md) for rollback. Do not use `docker compose down -v` on the legacy stack.
