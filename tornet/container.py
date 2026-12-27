"""Running inside a rootless Podman container (requirements RC1–RC4).

Inside a container, a port published on the host's 127.0.0.1 can only reach
Tor if Tor listens on the container's own address. Rootless Podman (pasta
and bridge networking) delivers those connections with the container's own
address as the source (pasta(1), "Handling of local traffic in pasta";
measured in docs/tor-reference.md, E4). So TorNet listens on that address
only and accepts only that address:

    SocksPort <own address>:<port>
    SocksPolicy accept <own address>/32,reject *

The address is read when the container starts, never at build time.
"""

import ipaddress
import os
import socket

from .errors import ConfigError, Unsupported

MARKER = "/run/.containerenv"     # created by Podman in every container


def in_container():
    return os.path.exists(MARKER)


def own_address():
    """The IPv4 address the container uses for its default route. A UDP
    'connect' only selects a route; it sends no packet."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))
        addr = s.getsockname()[0]
    except OSError:
        raise ConfigError("The container has no IPv4 network; cannot choose a SOCKS address.") from None
    finally:
        s.close()
    ip = ipaddress.IPv4Address(addr)
    if ip.is_loopback or ip.is_unspecified:
        raise ConfigError("The container's address is loopback or unspecified; refusing to listen on it.")
    return str(ip)


def apply(opts):
    """Make opts listen on the container's own address, restricted to it."""
    if not in_container():
        raise Unsupported("--container only works inside a Podman container. Outside a container "
                          "TorNet's SOCKS port is always 127.0.0.1.")
    addr = own_address()
    opts.socks_host = addr
    opts.socks_policy = [f"accept {addr}/32"]
    return addr
