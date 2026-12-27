"""Ask the Tor Project whether a request arrives from Tor, through Tor only."""

import time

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


ATTEMPTS = 3
RETRY_DELAY = 3.0


def check_via_tor(socks_port, host="127.0.0.1", timeout=30, attempts=ATTEMPTS, on_retry=None):
    """Return (is_tor, exit_ip). Never connects directly.

    The first request through a new circuit sometimes fails, so a failed
    request is retried (each time with a new Tor-only session) up to
    `attempts` times in all. An answer is never retried, even "not Tor".
    Raises the last requests.RequestException (or ValueError for a bad
    answer) if every attempt fails. on_retry(attempt, attempts) is called
    before each retry.
    """
    last = None
    for attempt in range(1, attempts + 1):
        if attempt > 1:
            if on_retry:
                on_retry(attempt, attempts)
            time.sleep(RETRY_DELAY)
        try:
            with tor_session(socks_port, host) as session:
                response = session.get(CHECK_URL, timeout=timeout)
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            last = exc
            continue
        return bool(data.get("IsTor")), data.get("IP")
    raise last
