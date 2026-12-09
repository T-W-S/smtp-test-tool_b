from unittest.mock import patch

from smtp_tool.services.auth_diagnostics import evaluate_spf, inspect_headers


def test_spf_evaluation():
    with patch("smtp_tool.services.auth_diagnostics.spf.query") as query:
        query.return_value.check.return_value = ("pass", 250, "authorized")
        result = evaluate_spf("192.0.2.1", "sender@example.com", "mail.example.com")
        assert result["verdict"] == "pass"
        assert result["source"] == "independent_dns_evaluation"
        query.assert_called_once_with(i="192.0.2.1", s="sender@example.com", h="mail.example.com", querytime=10)


def test_headers_are_reported_not_verified():
    result = inspect_headers(b"From: sender@example.com\r\nAuthentication-Results: mx.example; spf=pass\r\nReceived: from mail.example\r\n\r\nbody")
    assert result["source"] == "untrusted_reported_headers"
    assert result["headers"]["Authentication-Results"] == ["mx.example; spf=pass"]


def test_unsigned_message():
    from smtp_tool.services.auth_diagnostics import verify_dkim
    assert verify_dkim(b"From: sender@example.com\r\n\r\nBody")["status"] == "unsigned"


def test_alignment_modes():
    from smtp_tool.services.auth_diagnostics import evaluate_alignment
    assert evaluate_alignment("example.co.uk", "mail.example.co.uk", True, "", False)["verdict"] == "pass"
    assert evaluate_alignment("example.co.uk", "mail.example.co.uk", True, "", False, aspf="s")["verdict"] == "fail"
    assert evaluate_alignment("example.co.uk", "example.co.uk", False, "", False)["verdict"] == "fail"
    assert evaluate_alignment("example.co.uk", "", False, "example.co.uk", True)["verdict"] == "pass"


def test_real_dkim_signature_and_tampered_body():
    import base64
    import dkim
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from smtp_tool.services.auth_diagnostics import verify_dkim

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.TraditionalOpenSSL, serialization.NoEncryption())
    public = key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    raw = b"From: sender@example.com\r\nTo: recipient@example.net\r\nSubject: Test\r\n\r\nOriginal body\r\n"
    signed = dkim.sign(raw, b"mail", b"example.com", private, include_headers=[b"from", b"to", b"subject"]) + raw

    class Record:
        strings = (b"v=DKIM1; k=rsa; p=" + base64.b64encode(public),)

    with patch("dns.resolver.resolve", return_value=[Record()]) as resolve:
        result = verify_dkim(signed)
        assert result["signatures"][0]["verdict"] == "pass"
        assert result["signatures"][0]["domain"] == "example.com"
        assert result["signatures"][0]["selector"] == "mail"
        assert resolve.call_args.args[0].rstrip(".") == "mail._domainkey.example.com"
        # dkimpy raises a validation error for a mismatched body hash.
        assert verify_dkim(signed.replace(b"Original body", b"Modified body"))["signatures"][0]["verdict"] == "invalid_signature"


def test_combined_analysis_does_not_trust_reported_pass():
    from smtp_tool.services.auth_diagnostics import analyze_message
    raw = b"From: sender@example.com\r\nAuthentication-Results: mx.example; spf=pass; dkim=pass; dmarc=pass\r\n\r\nBody"
    record = {"status": "found", "spf_alignment": "r", "dkim_alignment": "r", "policy": "reject"}
    with patch("smtp_tool.services.dns_diagnostics.lookup_security", return_value=record):
        result = analyze_message(raw)
        assert result["alignment"]["verdict"] == "indeterminate"
        assert result["spf"] is None
        assert result["reported"]["headers"]["Authentication-Results"]
        with patch("smtp_tool.services.auth_diagnostics.evaluate_spf", return_value={"verdict": "fail"}):
            assert analyze_message(raw, "192.0.2.1", "sender@example.com", "mail.example.com")["alignment"]["verdict"] == "fail"
        with patch("smtp_tool.services.auth_diagnostics.evaluate_spf", return_value={"verdict": "pass"}):
            assert analyze_message(raw, "192.0.2.1", "sender@example.com", "mail.example.com")["alignment"]["verdict"] == "pass"


def test_combined_policy_fallback():
    from smtp_tool.services.auth_diagnostics import analyze_message
    record = {"status": "found", "spf_alignment": "s", "dkim_alignment": "r", "policy": "reject"}
    with patch("smtp_tool.services.dns_diagnostics.lookup_security", side_effect=[{"status": "missing"}, record]) as lookup:
        result = analyze_message(b"From: sender@mail.example.co.uk\r\n\r\nBody")
        assert lookup.call_args_list[0].args == ("dmarc", "mail.example.co.uk")
        assert lookup.call_args_list[1].args == ("dmarc", "example.co.uk")
        assert result["policy"] == record


def test_effective_subdomain_policy():
    from smtp_tool.services.auth_diagnostics import analyze_message
    raw = b"From: sender@mail.example.com\r\n\r\nBody"
    record = {"status": "found", "spf_alignment": "r", "dkim_alignment": "r",
              "policy": "reject", "subdomain_policy": "quarantine"}
    with patch("smtp_tool.services.dns_diagnostics.lookup_security", side_effect=[{"status": "missing"}, record]):
        result = analyze_message(raw)
        assert result["policy_domain"] == "example.com"
        assert result["effective_policy"] == "quarantine"
    with patch("smtp_tool.services.dns_diagnostics.lookup_security", return_value=record):
        result = analyze_message(raw)
        assert result["policy_domain"] == "mail.example.com"
        assert result["effective_policy"] == "reject"


def test_aligned_pass_takes_precedence_over_dns_uncertainty():
    from smtp_tool.services.auth_diagnostics import evaluate_alignment
    result = evaluate_alignment("example.com", "example.com", True,
                                "other.example.net", True, standard="9989",
                                discovery=lambda domain: {"status": "dns_error"})
    assert result["verdict"] == "pass"
