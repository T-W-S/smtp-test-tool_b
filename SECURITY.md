# Security policy

Intended for trusted local use only. No built-in access control; do not expose publicly. Report suspected vulnerabilities privately using GitHub repository security reporting if enabled, otherwise contact the owner privately.

Credentials are encrypted at rest; protect the key and database together. SMTP transcripts omit AUTH secrets and message payloads. Message logging is optional. Unfixed HIGH container findings are report-only under the owner's local-use risk acceptance; fixable HIGH and all CRITICAL findings remain blocking. See [assessment](docs/VULNERABILITY_ASSESSMENT.md).
