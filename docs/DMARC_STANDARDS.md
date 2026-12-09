# DMARC diagnostic modes

The dashboard defaults to RFC 9989 DNS-based discovery for alignment and combined EML analysis. RFC 7489 remains selectable for comparison; API callers omitting the standard retain legacy behavior.

Modern mode reports the policy source, effective policy, testing flag, deprecated tags and DNS tree-walk trace. A DNS existence check distinguishes NXDOMAIN from NODATA. Unknown DNS results are not proof of nonexistence. Authentication results and receiver disposition remain separate.

Manual alignment uses supplied authentication verdicts. Combined EML analysis uses current DNS, original message bytes and supplied SMTP identity. Neither reproduces historical DNS nor generates receiver aggregate or failure reports. Full conformance, DNS timeout behavior and live interoperability require further validation.

References: https://www.rfc-editor.org/rfc/rfc9989.html and https://www.rfc-editor.org/rfc/rfc7489.html
