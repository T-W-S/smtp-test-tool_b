from unittest.mock import patch
from types import SimpleNamespace
import pytest
import dns.resolver
from smtp_tool.services.dns_diagnostics import lookup_security

@pytest.mark.parametrize("kind,selector,record,status", [
    ("spf", "", b"v=spf1 -all", "found"),
    ("dkim", "test", b"v=DKIM1; p=", "revoked"),
    ("dmarc", "", b"v=DMARC1; p=reject", "found"),
    ("dmarc", "", b"v=DMARC1; p=bad", "invalid_policy"),
])
def test_dns_records(kind, selector, record, status):
    with patch("dns.resolver.resolve", return_value=[SimpleNamespace(strings=[record])]):
        assert lookup_security(kind, "example.com", selector)["status"] == status

def test_missing_record():
    with patch("dns.resolver.resolve", side_effect=dns.resolver.NXDOMAIN):
        assert lookup_security("spf", "example.com")["status"] == "missing"

def test_invalid_selector():
    with pytest.raises(ValueError):
        lookup_security("dkim", "example.com", "")
