"""Ask the Tor Project whether a request arrives from Tor, through Tor only."""

import requests

CHECK_URL = "https://check.torproject.org/api/ip"


def tor_session(socks_port, host="127.0.0.1"):
    """A requests session that can only use Tor's SOCKS port.

    socks5h makes Tor resolve hostnames (no local DNS). trust_env=False
    stops HTTP(S)_PROXY, ALL_PROXY and NO_PROXY from changing the route.
    """
    session = requests.Session()
    session.trust_env = False
    url = f"socks5h://{host}:{socks_port}"
    session.proxies = {"http": url, "https": url}
    return session


def check_via_tor(socks_port, host="127.0.0.1", timeout=30):
    """Return (is_tor, exit_ip). Raises requests.RequestException on failure.
    Never connects directly."""
    with tor_session(socks_port, host) as session:
        response = session.get(CHECK_URL, timeout=timeout)
    response.raise_for_status()
    data = response.json()
    return bool(data.get("IsTor")), data.get("IP")
