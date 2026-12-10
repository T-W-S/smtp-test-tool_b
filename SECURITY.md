# Security policy

Intended for trusted local use only. No built-in access control; do not expose publicly. Report suspected vulnerabilities privately using GitHub repository security reporting if enabled, otherwise contact the owner privately.

Credentials are encrypted at rest; protect the key and database together. SMTP transcripts omit AUTH secrets and message payloads. Message logging is optional. Unfixed HIGH container findings are report-only under the owner's local-use risk acceptance; fixable HIGH and all CRITICAL findings remain blocking. See [assessment](docs/VULNERABILITY_ASSESSMENT.md).

## Deployment security
Restrict application and Mailpit ports to trusted local clients. The application has no built-in authentication or comprehensive CSRF protection. Protect the credential key and database together, and do not commit either. SMTP transcripts omit AUTH and message payload but may contain addresses and server replies. Diagnostic uploads may contain private message data.

Report suspected vulnerabilities privately through the repository owner rather than publishing credentials or message samples. See [vulnerability assessment](docs/VULNERABILITY_ASSESSMENT.md) for the accepted local-only policy.
