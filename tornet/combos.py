"""Which upstream-proxy / transport combinations TorNet allows (RP9).

A combination is listed only after it reached bootstrap 100% in a capture
test (see docs/tor-reference.md, "Test results"). Everything else is refused.
"""

from .errors import Unsupported

# (transport or None for a direct connection to Tor, proxy scheme or None)
TESTED = {
    (None, None),
    (None, "socks5"),
    (None, "http"),
}


def check(transports, proxy_scheme):
    kinds = sorted(transports) or [None]
    for transport in kinds:
        if (transport, proxy_scheme) not in TESTED:
            what = transport or "a direct connection"
            via = {"socks5": "a SOCKS5 proxy", "http": "an HTTP CONNECT proxy"}.get(proxy_scheme, "no proxy")
            raise Unsupported(f"Using {what} through {via} is not supported: it was not tested "
                              "to work with TorNet, so TorNet refuses it rather than risk a leak.")
