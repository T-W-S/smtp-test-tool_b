# Development

Use a feature branch from main for future changes. The v2.1 refactor branch is retained for history. the development host is the acceptance environment; the production host is production.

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

Chromium browser tests are part of CI, alongside Mailpit integration, dependency audit, secret scanning, container scanning and release archive integrity. Use Mailpit on the development host for manual SMTP integration checks; do not send test messages to external recipients by default.

See [Installation](INSTALL.md) and [Configuration](CONFIGURATION.md).

## Browser tests

```bash
python -m playwright install chromium
python -m pytest tests/browser -ra
```

## Integrity and review

Regenerate SHA256SUMS when covered files change and verify with `python3 tools/checksums.py --check`. Review the diff, run tests, commit to a feature branch and open a pull request. Deploy to the development host before promoting to main. Never include runtime databases, credential keys or personal message samples in Git.
