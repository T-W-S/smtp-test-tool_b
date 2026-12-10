# DMARC diagnostic modes

The dashboard defaults to RFC 9989 DNS-based discovery for alignment and combined EML analysis. RFC 7489 remains selectable for comparison; API callers omitting the standard retain legacy behavior.

Modern mode reports the policy source, effective policy, testing flag, deprecated tags and DNS tree-walk trace. A DNS existence check distinguishes NXDOMAIN from NODATA. Unknown DNS results are not proof of nonexistence. Authentication results and receiver disposition remain separate.

Manual alignment uses supplied authentication verdicts. Combined EML analysis uses current DNS, original message bytes and supplied SMTP identity. Neither reproduces historical DNS nor generates receiver aggregate or failure reports. Full conformance, DNS timeout behavior and live interoperability require further validation.

References: https://www.rfc-editor.org/rfc/rfc9989.html and https://www.rfc-editor.org/rfc/rfc7489.html

## Choosing a model
Use modern discovery for current RFC 9989-oriented diagnostics and legacy mode to compare historical RFC 7489 behaviour. Modern discovery walks DNS labels and considers published policy, subdomain policy, nonexistent-subdomain policy and PSD indicators. Legacy mode uses an offline public suffix list. Inspect discovery trace and effective policy separately from alignment. Neither mode is a certified conformance implementation.

Example: an authenticated DKIM domain equal to the From domain aligns in strict and relaxed modes. A sibling subdomain may align in relaxed mode depending on organisational-domain discovery. Published reject policy does not itself prove a message failed.

References: [RFC 9989](https://www.rfc-editor.org/rfc/rfc9989.html), [RFC 7489](https://www.rfc-editor.org/rfc/rfc7489.html).
