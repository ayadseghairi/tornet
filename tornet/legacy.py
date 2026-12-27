"""TorNet 2.x API and CLI flags, kept working on top of managed mode.

Deprecated in 3.0 and removed no earlier than 4.0. Differences from 2.x:
nothing here touches the system Tor service or runs sudo; "change IP" is
SIGNAL NEWNYM on TorNet's own Tor, and the exit IP may stay the same.
"""

import atexit
import os
import random
import signal
import stat
import time
import warnings

from . import managed, paths, process
from .config import load_settings
from .errors import TorNetError

_LOOP_PREFIX = "loop-"
_LOOP_SUFFIX = ".pid"
_own_pidfile = None


def _deprecated(old, new):
    warnings.warn(f"tornet.{old}() is deprecated and will be removed in TorNet 4.0; use {new}.",
                  DeprecationWarning, stacklevel=3)


def _ip_through_tor():
    state, _ = managed.current()
    if state is None:
        return None
    from .ipcheck import check_via_tor
    try:
        _, ip = check_via_tor(state.socks_port, state.socks_host)
        return ip
    except Exception:
        return None


def get_current_ip():
    """Exit IP seen through TorNet's Tor, or None. Never connects directly."""
    _deprecated("get_current_ip", "tornet.exit_ip()")
    return _ip_through_tor()


def ma_ip():
    """2.x name for get_current_ip()."""
    _deprecated("ma_ip", "tornet.exit_ip()")
    return _ip_through_tor()


def initialize_environment():
    """Start TorNet's managed Tor if it is not running and wait for bootstrap
    100%. Returns True; raises TorNetError if Tor cannot connect (fail closed).
    The system Tor service is never touched."""
    _deprecated("initialize_environment", "tornet.start()")
    from . import api
    api.start(report=lambda line: None)
    return True


def change_ip():
    """Send NEWNYM to TorNet's Tor and return the exit IP afterwards (or None).
    The exit IP may be the same as before."""
    _deprecated("change_ip", "tornet.new_identity() and tornet.exit_ip()")
    managed.new_identity()
    time.sleep(1)
    return _ip_through_tor()


def parse_interval(value):
    """'60' or a range '60-120' (random each time), as in 2.x."""
    text = str(value)
    if "-" in text:
        low, high = (int(x) for x in text.split("-", 1))
        if low < 1 or high < low:
            raise ValueError("invalid interval range")
        return lambda: random.randint(low, high)
    seconds = int(text)
    if seconds < 1:
        raise ValueError("interval must be at least 1 second")
    return lambda: seconds


def change_ip_repeatedly(interval, count, report=print):
    """Every `interval` seconds send NEWNYM and report the exit IP, `count`
    times (0 = forever)."""
    _deprecated("change_ip_repeatedly", "the 'tornet rotate' command")
    rotate(interval, count, report)


def rotate(interval, count, report=print):
    next_wait = parse_interval(interval)
    done = 0
    while count == 0 or done < count:
        time.sleep(next_wait())
        managed.new_identity()
        time.sleep(1)
        ip = _ip_through_tor()
        done += 1
        if ip:
            report(f"New identity requested ({done}). Exit IP now: {ip} (it may be unchanged).")
        else:
            report(f"New identity requested ({done}), but the exit IP could not be checked through Tor.")


# Rotation loops (tornet rotate / tornet --interval) record a PID file so
# that 'tornet --stop' can stop exactly them, never by process name.

def write_loop_pidfile():
    global _own_pidfile
    directory = paths.ensure_private_dir(paths.runtime_dir())
    pid = os.getpid()
    path = directory / f"{_LOOP_PREFIX}{pid}{_LOOP_SUFFIX}"
    paths.write_private_file(path, f"{pid} {process.start_time(pid)}\n")
    _own_pidfile = path
    atexit.register(remove_loop_pidfile)


def remove_loop_pidfile():
    global _own_pidfile
    if _own_pidfile:
        try:
            os.unlink(_own_pidfile)
        except OSError:
            pass
        _own_pidfile = None


def _is_tornet_cmdline(argv):
    if any(os.path.basename(a) == "tornet" for a in argv[:2]):
        return True
    return any(a == "-m" and b in ("tornet", "tornet.cli") for a, b in zip(argv, argv[1:]))


def stop_loops(report=print):
    """Stop this user's rotation loops. Never stops Tor, never kills by name."""
    directory = paths.ensure_private_dir(paths.runtime_dir())
    stopped = 0
    for path in sorted(directory.glob(f"{_LOOP_PREFIX}*{_LOOP_SUFFIX}")):
        try:
            if not stat.S_ISREG(os.lstat(path).st_mode):
                continue
            pid_text, start_text = path.read_text().split()
            pid, start = int(pid_text), int(start_text)
        except FileNotFoundError:
            continue  # the loop exited between listing and reading
        except (OSError, ValueError):
            path.unlink(missing_ok=True)
            continue
        if pid != os.getpid() and process.matches(pid, start) \
                and _is_tornet_cmdline(process.cmdline(pid)):
            try:
                os.kill(pid, signal.SIGTERM)
                stopped += 1
                continue
            except ProcessLookupError:
                pass
        path.unlink(missing_ok=True)
    report(f"Stopped {stopped} TorNet rotation loop(s). Tor itself was not stopped "
           "(use 'tornet stop' for TorNet's own Tor).")
    return stopped


def auto_fix_instructions():
    """2.x --auto-fix installed packages. 3.0 only prints what to run."""
    return [
        "TorNet no longer installs anything. If something is missing, run the line for your system:",
        "  Fedora:        sudo dnf install tor",
        "  Debian/Ubuntu: sudo apt install tor",
        "  Arch Linux:    sudo pacman -S tor",
        "For bridges you also need Lyrebird (see 'tornet diagnose').",
        "Install TorNet itself with pipx or in a virtual environment; never with sudo pip.",
    ]
