# SMTP diagnostics

Connection tests report greeting, EHLO capabilities and TLS metadata where available. Send history distinguishes accepted, partial and failed submissions. Timestamped CLIENT/SERVER transcripts omit authentication secrets and message payloads. SMTP acceptance is not proof of final delivery. Use a local Mailpit profile for reproducible testing.

## SMTP conversation
```text
CLIENT: EHLO test.example.com
SERVER: 250 ...
CLIENT: MAIL FROM:<sender@example.com>
SERVER: 250 ...
CLIENT: RCPT TO:<recipient@example.net>
SERVER: 250 ...
CLIENT: DATA
SERVER: 354 ...
SERVER: 250 ...
```
Illustrative transcript; actual server responses vary. EHLO advertises capabilities. STARTTLS upgrades an existing connection; implicit TLS starts encrypted. Check certificate verification, protocol, cipher and certificate metadata when available. AUTH and message payload are excluded from the transcript.

| Response class | Interpretation |
|---|---|
| 2xx | Successful command |
| 3xx | More input required |
| 4xx | Temporary failure |
| 5xx | Permanent failure |

A final 250 means the server accepted responsibility, not that a mailbox received the message. Review each rejected recipient in partial acceptance results. See [RFC 5321](https://www.rfc-editor.org/rfc/rfc5321.html).
