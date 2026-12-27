"""TorNet: start, check and stop Tor on Linux, failing closed.

Only traffic you send through TorNet's SOCKS port (with remote DNS,
socks5h) goes through Tor. TorNet does not make you anonymous.
"""

from ._version import __version__
from .api import exit_ip, new_identity, session, socks_url, start, status, stop
from .errors import TorNetError
from .legacy import (change_ip, change_ip_repeatedly, get_current_ip,
                     initialize_environment, ma_ip)

__all__ = [
    "__version__", "start", "stop", "status", "new_identity", "exit_ip", "session",
    "socks_url", "TorNetError",
    # 2.x names, deprecated (removed no earlier than 4.0):
    "ma_ip", "get_current_ip", "change_ip", "initialize_environment", "change_ip_repeatedly",
]
