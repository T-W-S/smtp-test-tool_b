# Development

> Development draft.

Use the refactor/v2.1 branch. Keep main and Do172 unchanged until release approval.

## Automated validation

GitHub Actions runs Python tests and a Docker smoke test. The latter checks image build, application startup, non-root UID, bind-mount write permissions, database and key creation, and health recovery after restart.

For local Python tests with Python 3.12:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install '.[dev]'
export SMTP_CONFIG_DIR="$(mktemp -d)"
export SMTP_LOG_DIR="$(mktemp -d)"
python -m pytest --ignore=tests/e2e -ra
```

Browser tests are not yet part of the CI gate. Use Mailpit on Do175 for manual SMTP integration checks; do not send test messages to external recipients by default.

See [Installation](INSTALL.md) and [Configuration](CONFIGURATION.md).
