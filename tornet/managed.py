"""Managed mode: TorNet's own Tor process (requirements RM1–RM9)."""

import errno
import fcntl
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from . import control, paths, process
from .config import InstanceState, read_state, remove_state, write_state
from .errors import (AlreadyRunning, ConfigError, ControlError, NotConnected,
                     NotRunning, PermissionProblem, PortInUse, TorNotFound,
                     UnsupportedPlatformError)
from .redact import redact
from .torrc import TorConfig, render


def require_linux():
    if not sys.platform.startswith("linux"):
        raise UnsupportedPlatformError(
            "TorNet 3.0 supports Linux only. Do not install extra Python packages "
            "to work around this; they will not help.")


def find_tor(configured=None):
    if configured:
        if not (os.path.isabs(configured) and os.access(configured, os.X_OK)):
            raise TorNotFound(f"The configured tor binary {configured} is not an executable file.")
        return configured
    found = shutil.which("tor")
    if not found:
        raise TorNotFound(
            "The tor program is not installed. Install it with your package manager, "
            "for example: sudo dnf install tor  or  sudo apt install tor  "
            "(TorNet does not install anything itself).")
    return os.path.realpath(found)


def tor_version(tor):
    try:
        out = subprocess.run([tor, "--version"], capture_output=True, text=True, timeout=15,
                             env={"PATH": "/usr/bin:/bin"}).stdout
    except (OSError, subprocess.TimeoutExpired):
        raise TorNotFound(f"Could not run {tor} --version.") from None
    for word in out.split():
        if word[:1].isdigit():
            return word.rstrip(".")
    return "unknown"


def port_free(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((host, port))
        except OSError as exc:
            if exc.errno == errno.EADDRINUSE:
                return False
            raise
    return True


@contextmanager
def instance_lock():
    """Serialise start/stop between TorNet processes of this user."""
    run = paths.ensure_private_dir(paths.runtime_dir())
    fd = os.open(run / "lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def tor_argv(tor, data_dir, defaults_file):
    # Config comes on stdin ("-f -", tor(1)); the empty defaults file stops tor
    # from reading @CONFDIR@/torrc-defaults; --DataDirectory on the command line
    # lets other TorNet processes recognise this exact process in /proc.
    return [tor, "--defaults-torrc", str(defaults_file), "-f", "-", "--DataDirectory", str(data_dir)]


def verify(state):
    """True if the state file describes a live TorNet-managed Tor (RM6)."""
    return process.matches(state.pid, state.start_time,
                           [state.tor_binary, "--DataDirectory", state.data_dir])


def current():
    """The verified running instance, or None. Removes stale state."""
    state = read_state()
    if state is None:
        return None, None
    if verify(state):
        return state, None
    remove_state()
    return None, "Removed stale TorNet state (the recorded Tor process is gone); nothing was signalled."


@dataclass
class StartOptions:
    socks_port: int
    timeout: int
    tor_binary: str = None
    socks_host: str = "127.0.0.1"
    socks_policy: list = field(default_factory=list)
    extra_lines: list = field(default_factory=list)   # proxy/bridge torrc lines
    secrets: list = field(default_factory=list)       # strings to redact from output
    transports: list = field(default_factory=list)
    proxy_summary: str = None
    pt_version: str = None
    # Tor writes bridge and proxy addresses into warn/notice log lines even
    # with SafeLogging 1 (observed with Tor 0.4.9.18). With bridges or a
    # proxy on another machine, Tor therefore logs errors only.
    quiet_log: bool = False
    foreground: bool = False


@dataclass
class Layout:
    data_dir: Path
    run_dir: Path
    control_socket: Path
    log_file: Path
    startup_log: Path
    pid_file: Path
    defaults_file: Path


def layout():
    data = paths.ensure_private_dir(paths.data_dir())
    tor_data = paths.ensure_private_dir(data / "tor")
    run = paths.ensure_private_dir(paths.runtime_dir())
    sock = paths.check_socket_path(run / "control")
    defaults = tor_data / "defaults-torrc"
    if not defaults.exists():
        paths.write_private_file(defaults, "")
    return Layout(data_dir=tor_data, run_dir=run, control_socket=sock,
                  log_file=tor_data / "notice.log", startup_log=tor_data / "startup.log",
                  pid_file=run / "tor.pid", defaults_file=defaults)


def _startup_problems(path, secrets):
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return ""
    lines = [l.split("] ", 1)[-1] for l in text.splitlines() if "[warn]" in l or "[err]" in l]
    return redact(" ".join(lines[-4:]), secrets)


def _wait_control(proc, lay, deadline):
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            return None
        if lay.control_socket.exists():
            try:
                return control.connect(socket_path=lay.control_socket)
            except ControlError:
                pass
        time.sleep(0.2)
    return None


def _kill(proc_pid, start, ctl=None, grace=15):
    if ctl is not None:
        try:
            ctl.shutdown()
        except ControlError:
            pass
        ctl.close()
        if process.wait_gone(proc_pid, start, grace):
            return True
    if process.start_time(proc_pid) == start:
        os.kill(proc_pid, signal.SIGTERM)
        if process.wait_gone(proc_pid, start, 10):
            return True
        os.kill(proc_pid, signal.SIGKILL)
        return process.wait_gone(proc_pid, start, 5)
    return True


def start(opts, report=print):
    """Start TorNet's Tor and wait for bootstrap 100%. Returns the InstanceState.

    report(text) receives progress lines (already redacted). On any failure
    the Tor process started here is stopped again (fail closed)."""
    require_linux()
    tor = find_tor(opts.tor_binary)
    with instance_lock():
        state, note = current()
        if note:
            report(note)
        if state:
            raise AlreadyRunning(
                f"TorNet's Tor is already running (SOCKS {state.socks_host}:{state.socks_port}). "
                "Use 'tornet status' or 'tornet stop'.")
        if not port_free(opts.socks_host, opts.socks_port):
            raise PortInUse(
                f"Port {opts.socks_port} on {opts.socks_host} is already in use. Choose another "
                "with --socks-port, or set socks_port in the configuration file.")
        lay = layout()
        if lay.control_socket.exists() or lay.control_socket.is_symlink():
            lay.control_socket.unlink()
        # Start every run with a fresh Tor log, so an earlier run (for
        # example one with bridges) leaves nothing behind in it.
        if lay.log_file.exists() or lay.log_file.is_symlink():
            lay.log_file.unlink()
        cfg = TorConfig(data_dir=str(lay.data_dir), control_socket=str(lay.control_socket),
                        socks_port=opts.socks_port, log_file=str(lay.log_file),
                        log_level="err" if opts.quiet_log else "notice",
                        pid_file=str(lay.pid_file), socks_host=opts.socks_host,
                        socks_policy=list(opts.socks_policy), extra_lines=list(opts.extra_lines))
        torrc_text = render(cfg)
        log_fd = os.open(lay.startup_log, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        try:
            proc = subprocess.Popen(
                tor_argv(tor, lay.data_dir, lay.defaults_file),
                stdin=subprocess.PIPE, stdout=log_fd, stderr=subprocess.STDOUT,
                cwd=lay.data_dir, close_fds=True, start_new_session=True, umask=0o077,
                env={"PATH": "/usr/bin:/bin", "HOME": str(Path.home()), "LC_ALL": "C"})
        finally:
            os.close(log_fd)
        try:
            proc.stdin.write(torrc_text.encode())
            proc.stdin.close()
        except BrokenPipeError:
            pass
        del torrc_text  # holds the proxy password, if any
        start_ticks = None
        for _ in range(50):
            start_ticks = process.start_time(proc.pid)
            if start_ticks is not None or proc.poll() is not None:
                break
            time.sleep(0.02)
        ctl = None
        try:
            ctl = _wait_control(proc, lay, time.monotonic() + 30)
            if ctl is None:
                problems = _startup_problems(lay.startup_log, opts.secrets)
                if "Failed to bind" in problems or "Address already in use" in problems:
                    raise PortInUse(f"Tor could not open port {opts.socks_port}: it is in use.")
                raise NotConnected("Tor did not start. " + (problems or "No error message was logged."))
            if ctl.pid() != proc.pid:
                raise ControlError("The control socket belongs to a different Tor process; refusing it.")
            state = InstanceState(
                pid=proc.pid, start_time=start_ticks, data_dir=str(lay.data_dir),
                control_socket=str(lay.control_socket), socks_host=opts.socks_host,
                socks_port=opts.socks_port, tor_binary=tor, started_at=time.time(),
                transports=list(opts.transports), proxy=opts.proxy_summary)
            write_state(state)
            _wait_bootstrap(proc, ctl, opts, report, lay)
            ctl.close()
            return state, proc
        except BaseException:
            _kill(proc.pid, start_ticks, ctl)
            proc.wait(timeout=5) if proc.poll() is None else None
            remove_state()
            raise


def _describe(bs, secrets):
    text = f"{bs.progress}% ({bs.tag}): {bs.summary}"
    return redact(text, secrets)


def _wait_bootstrap(proc, ctl, opts, report, lay):
    deadline = time.monotonic() + opts.timeout
    last = None
    last_warning = None
    while True:
        if proc.poll() is not None:
            problems = _startup_problems(lay.log_file, opts.secrets) or \
                _startup_problems(lay.startup_log, opts.secrets)
            raise NotConnected("NOT CONNECTED: Tor exited during bootstrap. " + problems)
        try:
            bs = ctl.bootstrap()
        except ControlError:
            if proc.poll() is not None:
                continue
            raise
        line = _describe(bs, opts.secrets)
        if line != last:
            report(f"Bootstrap {line}")
            last = line
        if bs.warning:
            last_warning = redact(f"{bs.warning} ({bs.reason or 'no reason given'})", opts.secrets)
        if bs.done:
            return bs
        if time.monotonic() > deadline:
            why = f" Last warning from Tor: {last_warning}." if last_warning else \
                " Tor reported no error; the network, proxy or bridges may be blocked or down."
            raise NotConnected(
                f"NOT CONNECTED: bootstrap stopped at {line} after {opts.timeout} s.{why} "
                "Tor was stopped. Run 'tornet diagnose' for details.")
        time.sleep(0.5)


def stop(report=print):
    require_linux()
    with instance_lock():
        state, note = current()
        if state is None:
            raise NotRunning(note or "No TorNet instance is running.")
        ctl = None
        try:
            ctl = control.connect(socket_path=state.control_socket)
            if ctl.pid() != state.pid:
                ctl.close()
                ctl = None
        except (ControlError, PermissionProblem):
            ctl = None
        if ctl is None:
            report("Tor's control socket did not answer; sending SIGTERM to the verified Tor process.")
        if not _kill(state.pid, state.start_time, ctl):
            raise ControlError(f"Tor (PID {state.pid}) did not stop.")
        remove_state()
        return state


@dataclass
class Status:
    running: bool
    connected: bool = False
    bootstrap: object = None
    state: InstanceState = None
    listeners: list = field(default_factory=list)
    note: str = None


def status():
    require_linux()
    state, note = current()
    if state is None:
        return Status(running=False, note=note)
    try:
        with control.connect(socket_path=state.control_socket) as ctl:
            if ctl.pid() != state.pid:
                raise ControlError("The control socket answers for a different process.")
            bs = ctl.bootstrap()
            listeners = ctl.socks_listeners()
    except (ControlError, PermissionProblem) as exc:
        return Status(running=True, state=state, note=f"Tor is running but its control socket failed: {exc}")
    return Status(running=True, connected=bs.done, bootstrap=bs, state=state, listeners=listeners)


def new_identity():
    require_linux()
    state, note = current()
    if state is None:
        raise NotRunning(note or "No TorNet instance is running. Start one with 'tornet start'.")
    with control.connect(socket_path=state.control_socket) as ctl:
        if ctl.pid() != state.pid:
            raise ControlError("The control socket answers for a different process.")
        ctl.newnym()
    return state


def run_foreground(state, proc, report=print):
    """Stay attached until Tor exits or we get SIGINT/SIGTERM (RM9)."""
    stopping = {"flag": False}

    def handler(sig, frame):
        stopping["flag"] = True

    old = {s: signal.signal(s, handler) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
        while proc.poll() is None and not stopping["flag"]:
            time.sleep(0.5)
        if proc.poll() is None:
            report("Stopping Tor.")
            try:
                ctl = control.connect(socket_path=state.control_socket)
            except (ControlError, PermissionProblem):
                ctl = None
            _kill(state.pid, state.start_time, ctl)
            proc.wait(timeout=10)
        else:
            report(f"Tor exited (code {proc.returncode}).")
        remove_state()
        return proc.returncode
    finally:
        for s, h in old.items():
            signal.signal(s, h)
