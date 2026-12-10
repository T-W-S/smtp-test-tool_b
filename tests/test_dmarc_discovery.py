from smtp_tool.services.dmarc_discovery import discover, inherited_policy, walk_targets


def test_walk_bound():
    targets = list(walk_targets("a.b.c.d.e.f.g.h.i.example.com"))
    assert len(targets) == 8
    assert targets[1] == "e.f.g.h.i.example.com"
    assert targets[-1] == "com"


def test_highest_record_and_author_policy():
    records = {"mail.example.com": {"status": "found", "policy": "none"},
               "example.com": {"status": "found", "policy": "reject"}}
    result = discover("mail.example.com", lambda kind, domain: records.get(domain, {"status": "missing"}))
    assert result["organizational_domain"] == "example.com"
    assert result["policy_domain"] == "mail.example.com"


def test_psd_boundary():
    result = discover("mail.giant.bank.example", lambda kind, domain:
                      {"status": "found", "psd": "y", "policy": "reject"} if domain == "bank.example" else {"status": "missing"})
    assert result["organizational_domain"] == "giant.bank.example"
    assert result["policy_domain"] == "bank.example"


def test_inheritance():
    record = {"policy": "reject", "subdomain_policy": "quarantine", "nonexistent_policy": "none"}
    assert inherited_policy(record, False, None) == "reject"
    assert inherited_policy(record, True, True) == "quarantine"
    assert inherited_policy(record, True, False) == "none"
    assert inherited_policy(record, True, None) is None


def test_dns_error_not_missing():
    assert discover("example.com", lambda *_: {"status": "dns_error"})["status"] == "dns_error"


def test_modern_alignment_uses_discovered_boundary():
    from smtp_tool.services.auth_diagnostics import evaluate_alignment
    def discovery(name):
        return {"organizational_domain": "example.com"}
    result = evaluate_alignment("mail.example.com", "bounce.example.com", True, "", False,
                                standard="9989", discovery=discovery)
    assert result["verdict"] == "pass"
    assert result["standard"] == "RFC 9989"
    assert evaluate_alignment("mail.example.com", "bounce.example.com", True, "", False,
                              standard="9989", discovery=lambda _: {"status": "dns_error"})["verdict"] == "indeterminate"
