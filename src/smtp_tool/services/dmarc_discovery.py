"""RFC 9989 DNS tree-walk primitives, independent of the legacy PSL mode."""
from smtp_tool.services.dns_diagnostics import lookup_security
import dns.resolver
import dns.exception


def walk_targets(domain):
    """Yield at most eight names, starting with the original domain."""
    labels = domain.lower().rstrip(".").split(".")
    yield ".".join(labels)
    labels = labels[-7:] if len(labels) >= 8 else labels[1:]
    while labels:
        yield ".".join(labels)
        labels = labels[1:]


def discover(domain, lookup=None):
    """Discover organizational and policy domains; preserve DNS uncertainty."""
    lookup = lookup or (lambda kind, name: lookup_security(kind, name, modern=True))
    domain = domain.lower().rstrip(".")
    records = {}
    trace = []
    org = domain
    psd = None
    for target in walk_targets(domain):
        record = lookup("dmarc", target)
        trace.append({"domain": target, "status": record["status"]})
        if record["status"] == "dns_error":
            return {"status": "dns_error", "trace": trace}
        if record["status"] not in ("found", "invalid_policy"):
            continue
        records[target] = record
        org = target
        if record.get("psd") == "n":
            break
        if record.get("psd") == "y":
            psd = target
            if target != domain:
                org = ".".join(domain.split(".")[-(len(target.split(".")) + 1):])
            break
    policy_domain = next((name for name in (domain, org, psd) if name in records), None)
    return {"status": "found" if policy_domain else "missing",
            "organizational_domain": org, "policy_domain": policy_domain,
            "policy": records.get(policy_domain), "trace": trace}


def inherited_policy(record, inherited, exists):
    """Select policy without treating an uncertain existence check as NXDOMAIN."""
    if not inherited:
        return record.get("policy")
    if exists is None:
        return None
    return record.get("subdomain_policy" if exists else "nonexistent_policy") or record.get("policy")


def domain_exists(domain):
    """Distinguish NXDOMAIN from an existing name with no A record."""
    try:
        dns.resolver.resolve(domain + ".", "A", lifetime=2, search=False)
        return True
    except dns.resolver.NXDOMAIN:
        return False
    except dns.resolver.NoAnswer:
        return True
    except dns.exception.DNSException:
        return None
