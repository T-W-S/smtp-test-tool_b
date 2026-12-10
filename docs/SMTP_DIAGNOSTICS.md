# SMTP diagnostics

Connection tests report greeting, EHLO capabilities and TLS metadata where available. Send history distinguishes accepted, partial and failed submissions. Timestamped CLIENT/SERVER transcripts omit authentication secrets and message payloads. SMTP acceptance is not proof of final delivery. Use a local Mailpit profile for reproducible testing.
