"""Bridge store and bridge-line checks (requirements RB1–RB3).

Bridge lines are secrets: anyone who learns one can block it. They are
read from standard input or a file (never argv), stored in a 0600 file,
shown masked, and removed from every message by redact().
"""

import ipaddress
import os
import re
from dataclasses import dataclass

from . import paths
from .errors import ConfigError

TRANSPORTS = ("obfs4", "snowflake", "webtunnel", "meek_lite")
_TOKEN = re.compile(r'^[\x21-\x7e]+$')
_FORBIDDEN = set('"\\#')
_FPR = re.compile(r"^[0-9A-Fa-f]{40}$")
_B64 = re.compile(r"^[A-Za-z0-9+/]+={0,2}$")
_KEY = re.compile(r"^[A-Za-z0-9_-]+$")


@dataclass(frozen=True)
class Bridge:
    transport: str
    address: str
    fingerprint: str
    args: tuple          # ((key, value), ...)

    @property
    def line(self):
        parts = [self.transport, self.address]
        if self.fingerprint:
            parts.append(self.fingerprint)
        parts += [f"{k}={v}" for k, v in self.args]
        return " ".join(parts)

    def masked(self):
        fpr = f"fingerprint {self.fingerprint[:4]}…" if self.fingerprint else "no fingerprint"
        keys = ", ".join(k for k, _ in self.args) or "no arguments"
        return f"{self.transport:<9}  address hidden  {fpr}  arguments: {keys} (values hidden)"


def _address(text):
    host, sep, port = text.rpartition(":")
    if not sep or not port.isdigit() or not 1 <= int(port) <= 65535:
        raise ConfigError("A bridge address must be IP:PORT (IPv6 in brackets).")
    if host.startswith("[") and host.endswith("]"):
        ipaddress.IPv6Address(host[1:-1])
    else:
        try:
            ipaddress.IPv4Address(host)
        except ValueError:
            raise ConfigError("A bridge address must be an IP address, not a name.") from None
    return text


def _https(value, what):
    if not value.startswith("https://") or len(value) <= len("https://"):
        raise ConfigError(f"The {what} must be an https:// URL.")


def _check_transport_args(transport, args):
    d = dict(args)
    if transport == "obfs4":
        if "cert" in d:
            if not _B64.match(d["cert"]):
                raise ConfigError("obfs4: cert= must be base64.")
        elif not ("node-id" in d and "public-key" in d):
            raise ConfigError("obfs4: the line needs cert= (or the older node-id= and public-key=).")
        if d.get("iat-mode") not in ("0", "1", "2"):
            raise ConfigError("obfs4: the line needs iat-mode=0, 1 or 2.")
    elif transport == "snowflake":
        if "url" not in d:
            raise ConfigError("snowflake: the line needs url= (the broker).")
        _https(d["url"], "snowflake url=")
    elif transport == "webtunnel":
        if "url" not in d:
            raise ConfigError("webtunnel: the line needs url=.")
        _https(d["url"], "webtunnel url=")
    elif transport == "meek_lite":
        if "url" not in d:
            raise ConfigError("meek_lite: the line needs url=.")
        _https(d["url"], "meek_lite url=")


def parse_line(text):
    """Parse one bridge line. Error messages never repeat the line."""
    text = text.strip()
    if text.lower().startswith("bridge "):
        text = text[7:].strip()
    words = text.split()
    for w in words:
        if not _TOKEN.match(w) or _FORBIDDEN & set(w):
            raise ConfigError('A bridge line may only contain printable ASCII, without ", \\ or #.')
    if not words:
        raise ConfigError("The bridge line is empty.")
    transport = words[0]
    if transport not in TRANSPORTS:
        if re.match(r"^[\d\[]", transport):
            raise ConfigError("Plain bridges without a transport are not supported; they are easy to "
                              "detect. Use obfs4, snowflake, webtunnel or meek_lite.")
        raise ConfigError(f"Unsupported transport '{transport}'. Supported: {', '.join(TRANSPORTS)}.")
    if len(words) < 2:
        raise ConfigError("A bridge line needs at least a transport and IP:PORT.")
    address = _address(words[1])
    rest = words[2:]
    fingerprint = None
    if rest and "=" not in rest[0]:
        if not _FPR.match(rest[0]):
            raise ConfigError("The bridge fingerprint must be 40 hexadecimal characters.")
        fingerprint = rest[0].upper()
        rest = rest[1:]
    args = []
    for w in rest:
        key, sep, value = w.partition("=")
        if not sep or not _KEY.match(key) or not value:
            raise ConfigError("Bridge arguments must be key=value.")
        args.append((key, value))
    _check_transport_args(transport, args)
    return Bridge(transport, address, fingerprint, tuple(args))


def parse_many(text):
    """Parse several lines; blank lines and lines starting with # are skipped."""
    out = []
    for n, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        try:
            out.append(parse_line(raw))
        except ConfigError as exc:
            raise ConfigError(f"Line {n}: {exc}") from None
    return out


def store_path():
    return paths.config_dir() / "bridges.txt"


def load():
    path = store_path()
    if not path.exists():
        return []
    raw = paths.read_private_file(path, "bridge file").decode("utf-8", "replace")
    return parse_many(raw)


def save(bridges):
    path = store_path()
    if not bridges:
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
        return
    paths.write_private_file(path, "".join(b.line + "\n" for b in bridges))


def add(text):
    new = parse_many(text)
    if not new:
        raise ConfigError("No bridge lines found in the input.")
    current = load()
    lines = {b.line for b in current}
    added = [b for b in new if b.line not in lines and not lines.add(b.line)]
    save(current + added)
    return len(added), len(new) - len(added)


def remove(index):
    current = load()
    if not 1 <= index <= len(current):
        raise ConfigError(f"There is no bridge number {index} (see 'tornet bridge list').")
    del current[index - 1]
    save(current)


def torrc_lines(bridges, binary):
    from .torrc import plain_path
    transports = sorted({b.transport for b in bridges})
    lines = ["UseBridges 1", f"ClientTransportPlugin {','.join(transports)} exec {plain_path(binary, 'Lyrebird path')}"]
    lines += [f"Bridge {b.line}" for b in bridges]
    return lines


def secrets(bridges):
    out = []
    for b in bridges:
        out += [b.line, b.address, b.address.rsplit(":", 1)[0].strip("[]")]
        if b.fingerprint:
            out.append(b.fingerprint)
        out += [v for _, v in b.args if len(v) >= 4]
    return out
