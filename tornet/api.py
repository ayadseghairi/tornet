"""TorNet 3.0 Python API."""

from . import managed
from .config import load_settings
from .errors import NotRunning


def build_options(socks_port=None, timeout=None, foreground=False, tor_binary=None):
    settings = load_settings()
    return managed.StartOptions(
        socks_port=socks_port or settings.socks_port,
        timeout=timeout or settings.bootstrap_timeout,
        tor_binary=tor_binary or settings.tor_binary,
        foreground=foreground)


def start(socks_port=None, timeout=None, report=print):
    """Start TorNet's own Tor (if not running) and wait for bootstrap 100%.
    Returns the instance state. Raises a TorNetError subclass on failure;
    Tor is then stopped again."""
    state, _ = managed.current()
    if state is not None:
        st = managed.status()
        if st.connected:
            return state
    opts = build_options(socks_port, timeout)
    state, _proc = managed.start(opts, report=report)
    return state


def stop():
    return managed.stop(report=lambda line: None)


def status():
    return managed.status()


def new_identity():
    """SIGNAL NEWNYM: new connections use new circuits. The exit IP may not change."""
    return managed.new_identity()


def socks_url():
    """'socks5h://127.0.0.1:PORT' for the running instance (remote DNS)."""
    state, note = managed.current()
    if state is None:
        raise NotRunning(note or "No TorNet instance is running.")
    return f"socks5h://{state.socks_host}:{state.socks_port}"


def session():
    """A requests.Session that can only use TorNet's Tor (socks5h, trust_env=False)."""
    from .ipcheck import tor_session
    state, note = managed.current()
    if state is None:
        raise NotRunning(note or "No TorNet instance is running.")
    return tor_session(state.socks_port, state.socks_host)


def exit_ip():
    """Exit IP reported by check.torproject.org through Tor, or None. Never direct."""
    from .ipcheck import check_via_tor
    state, _ = managed.current()
    if state is None:
        return None
    try:
        return check_via_tor(state.socks_port, state.socks_host)[1]
    except Exception:
        return None
