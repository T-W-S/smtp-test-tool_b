"""Read-only DNS record diagnostics; not authentication verdicts."""
import re
import dns.resolver
import dns.exception


def lookup_security(kind: str, domain: str, selector: str = "", modern: bool = False) -> dict:
    domain = domain.strip().rstrip(".").lower()
    def valid_name(name):
        return len(name) <= 253 and all(re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label) for label in name.split("."))
    if kind not in {"spf", "dkim", "dmarc"} or not valid_name(domain):
        raise ValueError("Supply a valid ASCII domain and type: spf, dkim or dmarc")
    if kind == "dkim" and not valid_name(selector):
        raise ValueError("A valid DKIM selector is required")
    name = {"spf": domain, "dkim": f"{selector}._domainkey.{domain}", "dmarc": f"_dmarc.{domain}"}[kind]
    if len(name) > 253:
        raise ValueError("DNS name too long")
    result = {"success": True, "type": kind, "name": name, "records": [], "status": "missing"}
    try:
        answer = dns.resolver.resolve(name + ".", "TXT", lifetime=3, search=False)
        records = [b"".join(record.strings).decode("utf-8", errors="replace") for record in answer]
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        return result
    except dns.exception.DNSException:
        return {**result, "success": False, "status": "dns_error"}
    if kind == "spf":
        records = [r for r in records if re.match(r"^v=spf1(?:\s|$)", r, re.I)]
    elif kind == "dmarc":
        records = [r for r in records if re.match(r"^v=DMARC1\s*(?:;|$)", r)]
    result["records"] = records
    if not records:
        return result
    result["status"] = "multiple_records" if len(records) > 1 else "found"
    if len(records) == 1 and kind != "spf":
        tags = dict(part.strip().split("=", 1) for part in records[0].split(";") if "=" in part)
        tags = {k.strip(): v.strip() for k, v in tags.items()}
        if kind == "dmarc":
            result["policy"] = tags.get("p")
            result["subdomain_policy"] = tags.get("sp")
            result["dkim_alignment"] = tags.get("adkim", "r")
            result["spf_alignment"] = tags.get("aspf", "r")
            if tags.get("p") not in {"none", "quarantine", "reject"}:
                result["status"] = "invalid_policy"
            if modern:
                from urllib.parse import urlsplit
                result.update(nonexistent_policy=tags.get("np"), psd=tags.get("psd"),
                              testing=tags.get("t") == "y",
                              deprecated_tags=[tag for tag in ("pct", "rf", "ri") if tag in tags])
                policies = {"none", "quarantine", "reject"}
                if any(tags.get(tag) not in policies for tag in ("p", "sp", "np") if tag in tags) or "p" not in tags:
                    def valid_uri(uri):
                        try:
                            parsed = urlsplit(uri.strip())
                            return bool(parsed.scheme and (parsed.path or parsed.netloc))
                        except ValueError:
                            return False
                    if any(valid_uri(uri) for uri in tags.get("rua", "").split(",")):
                        result.update(status="found", policy="none", subdomain_policy=None, nonexistent_policy=None,
                                      policy_warning="Invalid policy tags; monitoring fallback")
                    else:
                        result["status"] = "invalid_policy"
                for tag, field in (("aspf", "spf_alignment"), ("adkim", "dkim_alignment")):
                    if result[field] not in ("r", "s"):
                        result[field] = "r"
        else:
            result["key_type"] = tags.get("k", "rsa")
            result["status"] = "found" if tags.get("p") else ("revoked" if "p" in tags else "missing_key")
    return result
