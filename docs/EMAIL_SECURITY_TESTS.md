# Email security tests

The SPF message preset accepts an optional sender query parameter on /get_test_data?test_type=spf. The sender is editable in the compose form. Use domains and recipients you control. Inspect Authentication-Results at the receiving system; the preset does not predict SPF results.

Read-only DNS diagnostics: GET /api/email-security/dns?type=spf&domain=example.com
Use type=dkim with selector=test, or type=dmarc. The endpoint returns record discovery status and raw TXT records. DMARC includes published policy and alignment modes; DKIM reports key presence or revocation.

DNS record inspection is distinct from SPF IP evaluation, DKIM signature verification and DMARC alignment verdicts. Independent checks and DMARC discovery are available in the dashboard as described below. DNS queries have a three-second resolver lifetime.

## Header inspection and input help

Choose Upload EML or Paste raw headers in Received header analysis. Pasted headers are submitted as a text file to the same inspection endpoint (2 MiB limit). Reported verdicts and routing hops are unverified; multiple reporting servers are shown separately. Use extracted values copies heuristic candidates only after confirmation, does not run checks, and clears simulated authentication pass flags. The first Received hop may be a relay; review the IP and HELO before evaluating SPF. DKIM verification requires the original unmodified EML because both signed headers and the message body hash must be checked. See https://www.rfc-editor.org/rfc/rfc6376.html. DNS record details can be expanded; a found record does not mean authentication passed.

## Independent checks
| Check | Inputs | Interpretation |
|---|---|---|
| SPF evaluation | Sending IP, envelope sender, HELO | Current DNS authorisation |
| DKIM verification | Original unmodified EML | Signature and body hash |
| DMARC alignment | From domain, authenticated SPF/DKIM domains and pass flags | Simulated alignment |
| Received headers | EML or pasted headers | Untrusted reported results |
| Combined analysis | EML and optional SMTP identity | Current DNS and independent checks |

Example SPF inputs: IP 192.0.2.10, sender bounce@example.com, HELO mail.example.com. These are documentation values, not a guaranteed passing test. For a controlled test use the actual connecting IP and envelope identity. DKIM requires the original message body, not just headers. Alignment requires at least one authenticated aligned identity; strict means exact domain, relaxed uses the selected discovery model.

## Header viewer
Expand Reported headers to inspect selected parsed headers in a read-only monospaced viewer. Copy headers copies this representation, not byte-exact original source. On local HTTP the clipboard fallback may select text for manual copying. Extracted routing and identity candidates are heuristic and must be reviewed before reuse. Export JSON preserves diagnostic results for comparison.

References: [SPF RFC 7208](https://www.rfc-editor.org/rfc/rfc7208.html), [DKIM RFC 6376](https://www.rfc-editor.org/rfc/rfc6376.html), [DMARC RFC 9989](https://www.rfc-editor.org/rfc/rfc9989.html).
