"""Identify processes safely through /proc, so a reused PID is never signalled."""

import os
import time


def start_time(pid):
    """Start time in clock ticks since boot (field 22 of /proc/PID/stat), or None."""
    try:
        with open(f"/proc/{pid}/stat", "r") as f:
            data = f.read()
    except OSError:
        return None
    try:
        # Field 2 (comm) may contain spaces and ')'; the rest starts after the last ')'.
        return int(data[data.rindex(")") + 2:].split()[19])
    except (ValueError, IndexError):
        return None


def uid(pid):
    try:
        return os.stat(f"/proc/{pid}").st_uid
    except OSError:
        return None


def cmdline(pid):
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            raw = f.read()
    except OSError:
        return []
    return [a.decode(errors="replace") for a in raw.split(b"\0") if a]


def matches(pid, expected_start, required_args=()):
    """True only if pid is alive, owned by us, started at expected_start and
    its command line contains every string in required_args (in order)."""
    if not isinstance(pid, int) or pid <= 1:
        return False
    if start_time(pid) != expected_start or uid(pid) != os.getuid():
        return False
    argv = cmdline(pid)
    pos = 0
    for arg in required_args:
        try:
            pos = argv.index(arg, pos) + 1
        except ValueError:
            return False
    return True


def state(pid):
    """Process state letter (field 3 of /proc/PID/stat), or None."""
    try:
        with open(f"/proc/{pid}/stat", "r") as f:
            data = f.read()
        return data[data.rindex(")") + 2:].split()[0]
    except (OSError, ValueError, IndexError):
        return None


def _gone(pid, expected_start):
    # A zombie (Z) or dead (X) process has exited; it only waits to be reaped
    # by its parent (TorNet itself in --foreground mode).
    return start_time(pid) != expected_start or state(pid) in ("Z", "X")


def wait_gone(pid, expected_start, timeout):
    """Wait until the process has exited (or the PID was reused). Returns True if gone."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _gone(pid, expected_start):
            return True
        time.sleep(0.1)
    return _gone(pid, expected_start)
