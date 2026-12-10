# Upgrading and rollback

## v2.0 to v2.1.0

This release requires fresh data. No automatic migration of plaintext credentials is provided. Record the existing Git revision, Compose configuration, image ID and mount locations before stopping the old stack.

```bash
git rev-parse HEAD
docker compose ps
docker compose images
docker inspect smtp-tool --format '{{json .Mounts}}'
```

Preserve the existing checkout and all data/volumes. Stop the old stack without `-v`. Use a separate checkout of the new release, verify SHA256SUMS, create fresh bind mounts and start the new stack as described in [INSTALL](INSTALL.md). Recreate SMTP profiles manually. Do not copy the old database.

## Acceptance

Verify version 2.1.0 at the health endpoint, Mailpit status, local message acceptance, inbox receipt, logs, SMTP transcript, settings and authentication diagnostics.

## Rollback

Stop the new stack and remove its containers without deleting data. Return to the original checkout and start the original Compose stack with its preserved image and data. Verify the old health endpoint and a local test. Keep the new data separately for investigation. Do not point either version at the other version's database.
