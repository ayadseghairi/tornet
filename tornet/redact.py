"""Remove secrets from any text TorNet prints.

Applied to every message, and in particular to text that comes from Tor
(bootstrap warnings, log lines), which can name bridges by address and
fingerprint (HOST=/HOSTADDR= fields, "host <fp> at <ip:port>").
"""

import ipaddress
import re

REDACTED = "[redacted]"

_IPV4 = re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d{1,3}){3})(:\d{1,5})?(?![\w.])")
_IPV6_BRACKET = re.compile(r"\[[0-9A-Fa-f:.]{2,}\](?::\d{1,5})?")
_FINGERPRINT = re.compile(r"(?<![0-9A-Fa-f])\$?[0-9A-Fa-f]{40}(?![0-9A-Fa-f])")
_HOST_FIELDS = re.compile(r"\b(HOST|HOSTADDR)=(\"[^\"]*\"|\S+)")
_URL_USERINFO = re.compile(r"(\b[a-zA-Z][a-zA-Z0-9+.-]*://)[^/@\s]*@")
_BRIDGE_ARGS = re.compile(
    r"\b(cert|node-id|public-key|url|front|fronts|ice|fingerprint|utls-imitate|"
    r"servername|addr|ver|password|user)=\S+", re.IGNORECASE)


def _keep_ip(text):
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        return False
    # 0.0.0.0/8 is "this network", never a real host; keeping it also keeps
    # Tor version strings such as 0.4.9.18 readable.
    return ip.is_loopback or ip.is_unspecified or (ip.version == 4 and ip.packed[0] == 0)


def redact(text, secrets=()):
    """Return text with secrets and addresses removed.

    secrets: exact strings to remove first (bridge lines, passwords, a
    remote proxy address). Loopback and unspecified addresses are kept,
    because TorNet's own SOCKS and proxy endpoints on 127.0.0.1 are useful
    in messages and reveal nothing.
    """
    if text is None:
        return text
    out = str(text)
    for secret in sorted((s for s in secrets if s), key=len, reverse=True):
        out = out.replace(secret, REDACTED)
    out = _HOST_FIELDS.sub(lambda m: f"{m.group(1)}={REDACTED}", out)
    out = _URL_USERINFO.sub(lambda m: f"{m.group(1)}{REDACTED}@", out)
    out = _BRIDGE_ARGS.sub(lambda m: f"{m.group(1)}={REDACTED}", out)
    out = _FINGERPRINT.sub(REDACTED, out)
    out = _IPV6_BRACKET.sub(REDACTED, out)
    out = _IPV4.sub(lambda m: m.group(0) if _keep_ip(m.group(1)) else REDACTED, out)
    return out
