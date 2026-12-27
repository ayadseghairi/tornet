"""tornet diagnose: local checks only, unless --network is given (RD1–RD3).

The output is meant to be pasted into a bug report, so it never contains
bridge lines, passwords or real IP addresses (everything goes through
redact()).
"""

import os
import platform
import socket
import stat
import sys
from dataclasses import dataclass

from . import __version__, managed, paths
from .errors import TorNetError

OK, WARN, FAIL, INFO = "ok", "warn", "FAIL", "info"


@dataclass
class Check:
    level: str
    topic: str
    text: str


def _dir_check(path, topic):
    if not os.path.lexists(path):
        return Check(INFO, topic, f"{path} does not exist yet (created on first use).")
    st = os.lstat(path)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        return Check(FAIL, topic, f"{path} is not a plain directory.")
    if st.st_uid != os.getuid():
        return Check(FAIL, topic, f"{path} is owned by another user.")
    if stat.S_IMODE(st.st_mode) & 0o077:
        return Check(WARN, topic, f"{path} has mode {stat.S_IMODE(st.st_mode):04o}; TorNet will tighten it to 0700.")
    return Check(OK, topic, f"{path} is private (0700).")


def _listening(port, host="127.0.0.1"):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def run(network=False, extra_checks=()):
    out = []
    out.append(Check(OK if sys.platform.startswith("linux") else FAIL, "platform",
                     f"{platform.system()} {platform.release()} ({'supported' if sys.platform.startswith('linux') else 'not supported: Linux only'})"))
    py_ok = sys.version_info >= (3, 11)
    out.append(Check(OK if py_ok else FAIL, "python", f"Python {platform.python_version()}" + ("" if py_ok else " (3.11 or newer needed)")))
    out.append(Check(INFO, "tornet", f"TorNet {__version__}"))

    settings = None
    try:
        from .config import load_settings, settings_path
        settings = load_settings()
        where = settings_path()
        out.append(Check(OK, "settings", f"{where} " + ("is valid and private." if where.exists() else "not present; defaults are used.")))
    except TorNetError as exc:
        out.append(Check(FAIL, "settings", str(exc)))

    try:
        tor = managed.find_tor(settings.tor_binary if settings else None)
        out.append(Check(OK, "tor", f"{tor}, version {managed.tor_version(tor)}"))
    except TorNetError as exc:
        out.append(Check(FAIL, "tor", str(exc)))

    out.extend(_transport_checks(settings))

    for topic, path in (("config dir", paths.config_dir()), ("data dir", paths.data_dir()),
                        ("runtime dir", paths.runtime_dir())):
        out.append(_dir_check(path, topic))

    state = None
    try:
        st = managed.status()
        if st.note:
            out.append(Check(WARN, "instance", st.note))
        if not st.running:
            out.append(Check(INFO, "instance", "TorNet's Tor is not running."))
            port = settings.socks_port if settings else 9350
            if _listening(port):
                out.append(Check(WARN, "socks port", f"Port {port} is already in use by another program; 'tornet start' would fail. Use --socks-port."))
            else:
                out.append(Check(OK, "socks port", f"Port {port} is free."))
        else:
            state = st.state
            if st.bootstrap is not None:
                bs = st.bootstrap
                level = OK if st.connected else WARN
                text = f"running (PID {state.pid}), bootstrap {bs.progress}% ({bs.tag})"
                if bs.warning:
                    text += f"; last warning: {bs.warning} ({bs.reason})"
                out.append(Check(level, "instance", text))
                out.append(Check(INFO, "socks", "Tor listens on: " + ", ".join(st.listeners)))
    except TorNetError as exc:
        out.append(Check(FAIL, "instance", str(exc)))

    out.extend(_system_tor_checks())
    for fn in extra_checks:
        out.extend(fn())

    if network:
        out.extend(_network_check(state))
    else:
        out.append(Check(INFO, "network", "Not tested (no network checks without --network)."))
    return out


def _transport_checks(settings):
    from . import bridges, pt
    checks = []
    try:
        configured = bridges.load()
    except TorNetError as exc:
        return [Check(FAIL, "bridges", str(exc))]
    needed = sorted({b.transport for b in configured})
    try:
        binary = pt.find(settings.pt_binary if settings else None)
        supported, version = pt.probe(binary)
        checks.append(Check(OK, "lyrebird", f"{binary}, version {version or 'unknown'}; supports: "
                            + (", ".join(sorted(supported)) or "none of obfs4, snowflake, webtunnel, meek_lite")))
        missing = sorted(set(needed) - supported)
        if missing:
            checks.append(Check(FAIL, "bridges", f"Configured bridges need {', '.join(missing)}, "
                                "which this Lyrebird does not support; 'tornet start' will refuse."))
    except TorNetError as exc:
        checks.append(Check(FAIL if needed else INFO, "lyrebird", str(exc)))
    if configured:
        counts = ", ".join(f"{sum(b.transport == t for b in configured)} {t}" for t in needed)
        checks.append(Check(INFO, "bridges", f"{len(configured)} configured ({counts}); 'tornet start' uses them."))
    else:
        checks.append(Check(INFO, "bridges", "None configured; 'tornet start' connects to Tor directly."))
    return checks


def _system_tor_checks():
    from . import system
    checks = []
    try:
        st = system.status()
        checks.append(Check(OK, "system tor", f"control socket {st.where}: Tor {st.version}, bootstrap {st.bootstrap.progress}%"))
    except TorNetError as exc:
        checks.append(Check(INFO, "system tor", str(exc)))
    checks.append(Check(INFO, "system tor", "Something is listening on 127.0.0.1:9050." if _listening(9050)
                        else "Nothing is listening on 127.0.0.1:9050."))
    return checks


def _network_check(state):
    if state is None:
        return [Check(INFO, "network", "Skipped: TorNet's Tor is not running (TorNet never tests the network directly).")]
    from .ipcheck import check_via_tor
    try:
        is_tor, _ip = check_via_tor(state.socks_port, state.socks_host)
    except Exception as exc:
        return [Check(FAIL, "network", f"check.torproject.org could not be reached through Tor ({type(exc).__name__}).")]
    return [Check(OK if is_tor else FAIL, "network",
                  "check.torproject.org sees this request coming from Tor." if is_tor
                  else "check.torproject.org does NOT see this request as coming from Tor.")]


def render(checks):
    width = max(len(c.topic) for c in checks)
    return "\n".join(f"[{c.level:>4}] {c.topic:<{width}}  {c.text}" for c in checks)
