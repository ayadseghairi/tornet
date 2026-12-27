"""TorNet 3.0 Python API."""

from . import managed
from .config import load_settings
from .errors import NotRunning


def build_options(socks_port=None, timeout=None, foreground=False, tor_binary=None,
                  proxy=None, proxy_password=None, proxy_password_file=None, interactive=None,
                  bridges=None, no_bridges=False):
    """proxy: 'socks5://[USER@]IP:PORT' or 'http://[USER@]IP:PORT'. The password
    comes from proxy_password (API only), proxy_password_file or a prompt.

    bridges: None uses the stored bridges (tornet bridge add); a string or a
    list of bridge lines uses those instead. If any bridges are configured,
    Tor never connects directly unless no_bridges=True."""
    from . import combos
    from . import proxy as proxymod
    settings = load_settings()
    opts = managed.StartOptions(
        socks_port=socks_port or settings.socks_port,
        timeout=timeout or settings.bootstrap_timeout,
        tor_binary=tor_binary or settings.tor_binary,
        foreground=foreground)
    from . import bridges as bridgemod
    if no_bridges:
        if bridges:
            from .errors import ConfigError
            raise ConfigError("Bridges were given together with --no-bridges.")
        chosen = []
    elif bridges is None:
        chosen = bridgemod.load()
    elif isinstance(bridges, str):
        chosen = bridgemod.parse_many(bridges)
    else:
        chosen = [b if isinstance(b, bridgemod.Bridge) else bridgemod.parse_line(b) for b in bridges]
    if chosen:
        opts.transports = sorted({b.transport for b in chosen})
        opts.secrets += bridgemod.secrets(chosen)

    scheme = None
    if proxy:
        p = proxymod.parse(proxy)
        proxymod.check_not_tor_socks(p, opts.socks_host, opts.socks_port)
        if proxy_password is not None:
            if not p.username:
                from .errors import ConfigError
                raise ConfigError("A proxy password needs a user name in the proxy URL.")
            password = proxymod._check_password(proxy_password)
        else:
            password = proxymod.read_password(p, proxy_password_file, interactive)
        opts.extra_lines += proxymod.torrc_lines(p, password, for_transport=bool(chosen))
        opts.secrets += proxymod.secrets(p, password)
        if p.username and chosen:
            from urllib.parse import quote as _q
            opts.secrets += [_q(password, safe="")]
        opts.proxy_summary = p.summary()
        scheme = p.scheme
    combos.check(set(opts.transports), scheme, auth=bool(proxy and p.username))
    opts.quiet_log = bool(chosen) or bool(proxy and not p.is_loopback)
    if chosen:
        from . import pt
        binary = pt.find(settings.pt_binary)
        opts.pt_version = pt.require(binary, set(opts.transports))
        opts.extra_lines += bridgemod.torrc_lines(chosen, binary)
    return opts


def start(socks_port=None, timeout=None, report=print, proxy=None, proxy_password=None,
          proxy_password_file=None, bridges=None, no_bridges=False):
    """Start TorNet's own Tor (if not running) and wait for bootstrap 100%.
    Returns the instance state. Raises a TorNetError subclass on failure;
    Tor is then stopped again."""
    state, _ = managed.current()
    if state is not None:
        st = managed.status()
        if st.connected:
            return state
    opts = build_options(socks_port, timeout, proxy=proxy, proxy_password=proxy_password,
                         proxy_password_file=proxy_password_file, interactive=False,
                         bridges=bridges, no_bridges=no_bridges)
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
