"""Upstream proxies for managed mode (requirements RP1–RP9).

socks5://[USER@]IP:PORT  -> Socks5Proxy (+ Socks5ProxyUsername/Password)
http://[USER@]IP:PORT    -> HTTPSProxy  (+ HTTPSProxyAuthenticator)

Tor's HTTPSProxy speaks HTTP CONNECT over plain TCP, so https:// is
refused rather than suggesting an encryption that does not happen.
Passwords never come from the command line: a 0600 file or a prompt.
"""

import getpass
import ipaddress
import re
import sys
import urllib.parse
from dataclasses import dataclass

from . import paths
from .errors import ConfigError
from .torrc import quote

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_URL = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]*)://([^/?#]*)$")


@dataclass(frozen=True)
class Proxy:
    scheme: str          # "socks5" or "http"
    host: str
    port: int
    username: str = None

    @property
    def is_loopback(self):
        return ipaddress.ip_address(self.host).is_loopback

    @property
    def kind(self):
        return "SOCKS5" if self.scheme == "socks5" else "HTTP CONNECT"

    def summary(self):
        """Safe to print and to store: a remote proxy's address is not included."""
        auth = " with user name/password" if self.username else ""
        if self.is_loopback:
            return f"{self.kind} proxy at {self.host}:{self.port}{auth}"
        return f"{self.kind} proxy on another machine (address hidden){auth}"


def parse(url):
    if not isinstance(url, str) or _CONTROL.search(url):
        raise ConfigError("The proxy URL contains a control character.")
    m = _URL.match(url.strip())
    if not m:
        raise ConfigError("The proxy must look like socks5://IP:PORT or http://IP:PORT "
                          "(no path, no query).")
    scheme, rest = m.group(1).lower(), m.group(2)
    if scheme == "https":
        raise ConfigError(
            "https:// proxies are not supported: Tor talks to an HTTP proxy with plain, "
            "unencrypted HTTP CONNECT. Use http://IP:PORT if that is what you have, and "
            "prefer a local encrypted tunnel (for example ssh -D).")
    if scheme == "socks5h":
        raise ConfigError("Use socks5:// for the upstream proxy. Tor connects to relays by IP "
                          "address, so there is no hostname for the proxy to resolve.")
    if scheme not in ("socks5", "http"):
        raise ConfigError(f"Unsupported proxy type '{scheme}'. Supported: socks5://, http://.")
    username = None
    if "@" in rest:
        userinfo, rest = rest.rsplit("@", 1)
        if ":" in userinfo:
            raise ConfigError(
                "Do not put a password in the proxy URL: it would be visible to other users "
                "in the process list and in your shell history. Give only the user name in "
                "the URL and use --proxy-password-file or the password prompt.")
        if not userinfo:
            raise ConfigError("The proxy user name is empty.")
        if len(userinfo.encode()) > 255:
            raise ConfigError("The proxy user name is longer than 255 bytes.")
        username = userinfo
    if rest.startswith("["):
        raise ConfigError("IPv6 proxy addresses are not supported in TorNet 3.0.0.")
    host, sep, port_text = rest.rpartition(":")
    if not sep or not port_text.isdigit():
        raise ConfigError("The proxy URL needs an explicit port, for example socks5://127.0.0.1:1080.")
    try:
        ip = ipaddress.IPv4Address(host)
    except ValueError:
        raise ConfigError(
            "The proxy host must be an IPv4 address, not a name: Tor would look a name up "
            "with your normal DNS resolver, outside Tor.") from None
    if ip.is_unspecified or ip.is_multicast or ip == ipaddress.IPv4Address("255.255.255.255"):
        raise ConfigError("The proxy address is not a usable host address.")
    port = int(port_text)
    if not 1 <= port <= 65535:
        raise ConfigError("The proxy port must be from 1 to 65535.")
    return Proxy(scheme=scheme, host=str(ip), port=port, username=username)


# Usual SOCKS ports of a Tor on this machine: the tor service (9050) and
# Tor Browser (9150).
TOR_SOCKS_PORTS = (9050, 9150)


def check_not_tor_socks(proxy, socks_host, socks_port):
    """Refuse an upstream proxy that is a Tor SOCKS port on this machine.

    Tor through Tor is not supported. For a proxy on another machine TorNet
    cannot know what listens on a port, so only local addresses are checked.
    """
    local = proxy.is_loopback or proxy.host == socks_host or ipaddress.ip_address(proxy.host).is_unspecified
    if not local:
        return
    if proxy.port == socks_port:
        raise ConfigError("The upstream proxy cannot be TorNet's own SOCKS port.")
    if proxy.port in TOR_SOCKS_PORTS:
        raise ConfigError(
            f"The upstream proxy {proxy.host}:{proxy.port} is the usual SOCKS port of a Tor on this "
            "machine (9050: the tor service, 9150: Tor Browser). Running Tor through Tor is not "
            "supported; use a proxy that is not Tor, or no proxy.")



def _check_password(password):
    if not password:
        raise ConfigError("The proxy password is empty.")
    if _CONTROL.search(password):
        raise ConfigError("The proxy password contains a control character (such as a newline).")
    if len(password.encode()) > 255:
        raise ConfigError("The proxy password is longer than 255 bytes.")
    return password


def read_password(proxy, password_file=None, interactive=None):
    """Return the password for proxy, or None if the proxy has no user name."""
    if proxy.username is None:
        if password_file:
            raise ConfigError("--proxy-password-file needs a user name in the proxy URL (USER@IP:PORT).")
        return None
    if password_file:
        raw = paths.read_private_file(password_file, "proxy password file")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise ConfigError("The proxy password file is not UTF-8 text.") from None
        if text.endswith("\r\n"):
            text = text[:-2]
        elif text.endswith("\n"):
            text = text[:-1]
        return _check_password(text)
    if interactive is None:
        interactive = sys.stdin.isatty()
    if not interactive:
        raise ConfigError("The proxy needs a password: use --proxy-password-file FILE (mode 0600) "
                          "when not running in a terminal.")
    return _check_password(getpass.getpass(f"Password for proxy user '{proxy.username}': "))


def _for_transport(text):
    """Percent-encode for TOR_PT_PROXY.

    With bridges, Tor does not log in to the proxy itself: it hands the
    credentials to the pluggable transport inside TOR_PT_PROXY, which the PT
    spec defines as an RFC 3986 URI. Tor 0.4.9.18 inserts them without
    escaping (src/feature/client/transports.c, get_pt_proxy_uri), so a
    password with '#', a space, '/', '?', '%' ... broke Lyrebird's login
    (test E3b). Encoding them here gives a valid URI; Lyrebird decodes it.
    """
    encoded = urllib.parse.quote(text, safe="")
    if len(encoded) > 255:
        raise ConfigError("With bridges, the proxy user name and password must each be at most "
                          "255 characters after URL encoding; this one is longer.")
    return encoded


def torrc_lines(proxy, password, for_transport=False):
    """torrc lines for the proxy (options listed in docs/tor-reference.md).

    for_transport: bridges are used, so the credentials reach the proxy
    through the pluggable transport (see _for_transport)."""
    addr = f"{proxy.host}:{proxy.port}"
    user, pw = proxy.username, password
    if user and for_transport:
        user, pw = _for_transport(user), _for_transport(pw)
    if proxy.scheme == "socks5":
        lines = [f"Socks5Proxy {addr}"]
        if user:
            lines += [f"Socks5ProxyUsername {quote(user)}",
                      f"Socks5ProxyPassword {quote(pw)}"]
        return lines
    lines = [f"HTTPSProxy {addr}"]
    if user:
        if ":" in user:
            raise ConfigError("An HTTP proxy user name cannot contain ':'.")
        lines.append(f"HTTPSProxyAuthenticator {quote(user + ':' + pw)}")
    return lines


def secrets(proxy, password):
    """Strings to remove from any output."""
    out = [password] if password else []
    if not proxy.is_loopback:
        out += [f"{proxy.host}:{proxy.port}", proxy.host]
    return out
