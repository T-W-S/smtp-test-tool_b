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
