"""Independent SPF checks and untrusted received-header inspection."""
import ipaddress
from email import policy
from email.parser import BytesParser

import spf


def evaluate_spf(ip: str, sender: str, helo: str) -> dict:
    ip = str(ipaddress.ip_address(ip))
    sender = sender.strip()
    helo = helo.strip()
    if not helo or len(helo) > 253 or len(sender) > 254:
        raise ValueError("Supply a valid HELO identity and envelope sender")
    if any(c.isspace() for c in sender + helo):
        raise ValueError("Whitespace is not allowed in SMTP identities")
    if sender and ("@" not in sender or not sender.rsplit("@", 1)[1]):
        raise ValueError("Supply an envelope email address or leave it empty for HELO")
    query = spf.query(i=ip, s=sender, h=helo, querytime=10)
    verdict, code, explanation = query.check()
    return {"success": True, "verdict": verdict, "smtp_code": code,
            "explanation": explanation, "ip": ip, "sender": sender,
            "helo": helo, "source": "independent_dns_evaluation"}


def inspect_headers(raw: bytes) -> dict:
    if not raw or len(raw) > 2 * 1024 * 1024:
        raise ValueError("Supply an EML message or headers up to 2 MiB")
    message = BytesParser(policy=policy.default).parsebytes(raw, headersonly=True)
    fields = ("From", "Return-Path", "Authentication-Results", "Received-SPF",
              "DKIM-Signature", "Received", "ARC-Authentication-Results")
    return {"success": True, "source": "untrusted_reported_headers",
            "headers": {name: [str(v) for v in message.get_all(name, [])] for name in fields}}


def verify_dkim(raw: bytes) -> dict:
    import dkim
    import dns.resolver
    import dns.exception
    if not raw or len(raw) > 2 * 1024 * 1024:
        raise ValueError("Supply an original EML message up to 2 MiB")
    message = BytesParser(policy=policy.default).parsebytes(raw, headersonly=True)
    signatures = message.get_all("DKIM-Signature", [])
    if len(signatures) > 10:
        raise ValueError("At most ten signatures can be verified per message")
    def dnsfunc(name, timeout=3):
        try:
            records = dns.resolver.resolve(name.decode("ascii"), "TXT", lifetime=min(timeout, 3), search=False)
            values = [b"".join(record.strings) for record in records]
            return values[0] if len(values) == 1 else None
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            return None
    verifier = dkim.DKIM(raw)
    results = []
    for index, signature in enumerate(signatures):
        tags = dict(part.strip().split("=", 1) for part in str(signature).split(";") if "=" in part)
        tags = {key.strip(): value.strip() for key, value in tags.items()}
        try:
            verdict = "pass" if verifier.verify(idx=index, dnsfunc=dnsfunc) else "fail"
        except dns.exception.DNSException:
            verdict = "dns_error"
        except (dkim.DKIMException, ValueError):
            verdict = "invalid_signature"
        results.append({"domain": tags.get("d"), "selector": tags.get("s"), "verdict": verdict})
    return {"success": True, "source": "independent_signature_verification", "signatures": results,
            "status": "checked" if signatures else "unsigned"}


def evaluate_alignment(from_domain: str, spf_domain: str, spf_pass: bool,
                       dkim_domain: str, dkim_pass: bool, aspf: str = "r", adkim: str = "r") -> dict:
    import re
    import tldextract
    extract = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True)
    def normalize(domain):
        domain = domain.strip().rstrip(".").lower()
        if domain and (len(domain) > 253 or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in domain.split("."))):
            raise ValueError("Invalid domain")
        return domain
    from_domain, spf_domain, dkim_domain = map(normalize, (from_domain, spf_domain, dkim_domain))
    if not from_domain or aspf not in ("r", "s") or adkim not in ("r", "s"):
        raise ValueError("Supply a From domain and valid alignment modes")
    def aligned(domain, mode):
        if not domain:
            return False
        if domain == from_domain:
            return True
        if mode == "s":
            return False
        a = extract(domain).top_domain_under_public_suffix
        b = extract(from_domain).top_domain_under_public_suffix
        return bool(a and b and a == b)
    spf_aligned = aligned(spf_domain, aspf)
    dkim_aligned = aligned(dkim_domain, adkim)
    return {"success": True, "source": "user_supplied_authentication_inputs",
            "spf_aligned": spf_aligned, "dkim_aligned": dkim_aligned,
            "verdict": "pass" if (spf_pass and spf_aligned) or (dkim_pass and dkim_aligned) else "fail",
            "aspf": aspf, "adkim": adkim}


def analyze_message(raw: bytes, ip: str = "", sender: str = "", helo: str = "") -> dict:
    """Compare current DNS checks with reported headers; never infer SMTP identity."""
    import tldextract
    from smtp_tool.services.dns_diagnostics import lookup_security
    reported = inspect_headers(raw)
    message = BytesParser(policy=policy.default).parsebytes(raw, headersonly=True)
    from_headers = message.get_all("From", [])
    if len(from_headers) != 1 or len(from_headers[0].addresses) != 1:
        raise ValueError("A single From mailbox is required")
    domain = from_headers[0].addresses[0].domain.lower()
    if not domain:
        raise ValueError("From mailbox must have a domain")
    extract = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True)
    org = extract(domain).top_domain_under_public_suffix
    record = lookup_security("dmarc", domain)
    policy_domain = domain
    if record["status"] == "missing" and org and org != domain:
        record = lookup_security("dmarc", org)
        policy_domain = org
    effective_policy = None
    if record["status"] == "found":
        effective_policy = (record.get("subdomain_policy") if policy_domain != domain else None) or record.get("policy")
    signatures = verify_dkim(raw)
    spf_result = evaluate_spf(ip, sender, helo) if ip else None
    spf_domain = sender.rsplit("@", 1)[-1] if sender else helo
    alignment = {"verdict": "indeterminate"}
    if record["status"] == "found":
        modes = {"aspf": record["spf_alignment"], "adkim": record["dkim_alignment"]}
        checks = [evaluate_alignment(domain, spf_domain, bool(spf_result and spf_result["verdict"] == "pass"),
                                     sig["domain"] or "", sig["verdict"] == "pass", **modes)
                  for sig in signatures["signatures"]]
        if not checks:
            checks = [evaluate_alignment(domain, spf_domain, bool(spf_result and spf_result["verdict"] == "pass"), "", False, **modes)]
        passed = any(check["verdict"] == "pass" for check in checks)
        uncertain = spf_result is None or spf_result["verdict"] == "temperror" or any(sig["verdict"] == "dns_error" for sig in signatures["signatures"])
        alignment = {"verdict": "pass" if passed else ("indeterminate" if uncertain else "fail"), "checks": checks}
    return {"success": True, "from_domain": domain, "policy": record,
            "policy_domain": policy_domain, "effective_policy": effective_policy,
            "spf": spf_result, "dkim": signatures, "alignment": alignment,
            "reported": reported, "source": "current_dns_and_supplied_smtp_identity"}
