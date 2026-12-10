# Email security tests

The SPF message preset accepts an optional sender query parameter on /get_test_data?test_type=spf. The sender is editable in the compose form. Use domains and recipients you control. Inspect Authentication-Results at the receiving system; the preset does not predict SPF results.

Read-only DNS diagnostics: GET /api/email-security/dns?type=spf&domain=example.com
Use type=dkim with selector=test, or type=dmarc. The endpoint returns record discovery status and raw TXT records. DMARC includes published policy and alignment modes; DKIM reports key presence or revocation.

These are exact-name DNS lookups, not SPF IP evaluation, DKIM signature verification or DMARC alignment verdicts. DMARC organizational-domain fallback is not implemented. The dashboard interface is pending. DNS queries have a three-second resolver lifetime.

## Header inspection and input help

Choose Upload EML or Paste raw headers in Received header analysis. Pasted headers are submitted as a text file to the same inspection endpoint (2 MiB limit). Reported verdicts and routing hops are unverified; multiple reporting servers are shown separately. Use extracted values copies heuristic candidates only after confirmation, does not run checks, and clears simulated authentication pass flags. The first Received hop may be a relay; review the IP and HELO before evaluating SPF. DKIM verification requires the original unmodified EML because both signed headers and the message body hash must be checked. See https://www.rfc-editor.org/rfc/rfc6376.html. DNS record details can be expanded; a found record does not mean authentication passed.
