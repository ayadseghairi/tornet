"""Which upstream-proxy / transport combinations TorNet allows (RP9).

A combination is listed only after that exact combination reached
bootstrap 100% in a capture test with no traffic outside the proxy (or,
without a proxy, only the traffic the transport is documented to send).
Results: docs/tor-reference.md (E2, E3). Everything else is refused.

Keys: (transport or None for a direct connection to Tor,
       None | "socks5" | "socks5-auth" | "http" | "http-auth")
"""

from .errors import Unsupported

TESTED = {
    # Direct Tor connection: E1, E2.
    (None, None),
    (None, "socks5"),
    (None, "socks5-auth"),
    (None, "http"),
    (None, "http-auth"),
    # Bridges with Lyrebird 0.10.0: E3 rerun with the fixed leak check, and
    # E3b for the password combinations (special-character password).
    ("obfs4", None),
    ("obfs4", "socks5"),
    ("obfs4", "socks5-auth"),
    ("obfs4", "http"),
    ("obfs4", "http-auth"),
    ("meek_lite", None),
    ("meek_lite", "socks5"),
    ("meek_lite", "socks5-auth"),
    ("meek_lite", "http"),
    ("meek_lite", "http-auth"),
    # Snowflake only without a proxy: through SOCKS5 it needs UDP ASSOCIATE,
    # and through HTTP CONNECT it did not bootstrap (E3).
    ("snowflake", None),
    # WebTunnel: not tested (no bridge line available), so not listed.
}

_PROXY_WORDS = {None: "no proxy", "socks5": "a SOCKS5 proxy",
                "socks5-auth": "a SOCKS5 proxy with a password",
                "http": "an HTTP CONNECT proxy", "http-auth": "an HTTP CONNECT proxy with a password"}


def key(scheme, auth=False):
    if scheme is None:
        return None
    return f"{scheme}-auth" if auth else scheme


def check(transports, proxy_scheme, auth=False):
    k = key(proxy_scheme, auth)
    for transport in sorted(transports) or [None]:
        if (transport, k) not in TESTED:
            what = transport or "a direct connection"
            raise Unsupported(f"Using {what} through {_PROXY_WORDS[k]} is not supported: that "
                              "combination did not pass TorNet's tests, so TorNet refuses it "
                              "rather than risk a leak or a silent failure.")
