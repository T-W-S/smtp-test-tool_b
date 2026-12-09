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
