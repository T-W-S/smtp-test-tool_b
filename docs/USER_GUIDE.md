# User guide

Select a profile (Mailpit - Local Inbox for local tests), enter sender and recipients, choose a preset or compose a message, then send. Inspect acceptance and rejected recipients in Logs; do not resend to already accepted recipients after partial acceptance. Open Test Inbox to inspect received messages. Save addresses from their dropdowns without losing the draft. Use Email Security for DNS checks, SPF IP evaluation, original EML signature verification, alignment and JSON reports. Use the sidebar toggle and appearance selector to customise the dashboard.

## Getting started
Select Mailpit - Local Inbox, test the connection, enter a sender and recipient such as sender@example.com and recipient@example.net, choose Plain Text and send. Open Test Inbox to inspect the captured message. No external relay is needed.

## Dashboard controls
The sidebar can be collapsed on desktop. Appearance supports light, dark and system settings. Saved addresses can be added without losing the current draft. Select an SMTP profile before generating a preset.

| Preset | Purpose |
|---|---|
| Plain Text | Basic text delivery |
| HTML Email | HTML rendering |
| EICAR | Antivirus detection in an authorised test environment |
| Malformed PDF | Attachment handling |
| SPF | Receiver authentication behaviour |

Ordinary attachments remain supported. Review sender, recipient, CC/BCC, subject and body before sending. A partial acceptance result means some recipients were accepted; do not blindly resend to everyone.

## Logs and diagnostics
Open Logs and inspect a message's details and sanitised SMTP conversation. Use Email Security for DNS lookups, SPF evaluation, DKIM verification, alignment and received headers. See [SMTP diagnostics](SMTP_DIAGNOSTICS.md) and [email security](EMAIL_SECURITY_TESTS.md).
