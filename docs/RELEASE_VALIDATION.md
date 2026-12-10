# Release validation

Baseline CI [48431833322](https://github.com/T-W-S/smtp-test-tool_b/actions/runs/48431833322) passed, including custom EHLO hostname and real Mailpit delivery. Final documentation and release archive validation remain pending.

Acceptance checklist: verify checksums, build and health, SMTP profile persistence, TLS diagnostics, Mailpit delivery, transcript privacy, saved-address draft preservation, themes/sidebar, all advanced settings, authentication diagnostics and JSON export. Verify release archive checksum. the development host acceptance passed and the owner approved proceeding with production deployment after release preparation.

## Evidence
- [UI-024 CI](https://github.com/T-W-S/smtp-test-tool_b/actions/runs/48441119681): passed.
- [Version preparation CI](https://github.com/T-W-S/smtp-test-tool_b/actions/runs/48441932341): passed.
- [Release integration PR](https://github.com/T-W-S/smtp-test-tool_b/pull/11): merged.
- the development host operator acceptance: all final viewer checks passed, 10 December 2026.

## Production checklist
- [ ] Final documentation commit CI
- [ ] Release archive and checksum verification
- [ ] Preserve previous production installation and data
- [ ] Verify health version and Mailpit availability
- [ ] Send and receive a local test message
- [ ] Inspect logs, TLS and authentication diagnostics
- [ ] Record production acceptance

Production results are not yet available.
