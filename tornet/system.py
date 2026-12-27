"""System mode: use an already-running system Tor, read-only (RY1–RY4).

TorNet never starts, stops, reloads or reconfigures system Tor. The only
control commands used here are PROTOCOLINFO/AUTHCHALLENGE/AUTHENTICATE
(SAFECOOKIE), GETINFO, and SIGNAL NEWNYM when the user asks for it.
"""

import grp
import os
import stat
from dataclasses import dataclass, field

from . import control
from .errors import NotRunning, PermissionProblem

# Debian/Ubuntu and Fedora packages use /run/tor/control.
DEFAULT_SOCKETS = ("/run/tor/control", "/var/run/tor/control")


def _group_hint(path):
    """Name the group that may read path's directory, for the error message."""
    try:
        st = os.stat(os.path.dirname(path))
        group = grp.getgrgid(st.st_gid).gr_name
    except (OSError, KeyError):
        return ""
    if stat.S_IMODE(st.st_mode) & 0o050 == 0:
        return ""
    return (f" The directory is readable by the group '{group}'. To allow your user, an "
            f"administrator can run: sudo usermod -aG {group} $USER  (then log out and in). "
            "TorNet does not run this itself.")


def endpoint(socket_path=None, port=None):
    if socket_path or port:
        return socket_path, port
    for path in DEFAULT_SOCKETS:
        if os.path.exists(path):
            return path, None
        parent = os.path.dirname(path)
        if os.path.isdir(parent) and not os.access(parent, os.X_OK):
            raise PermissionProblem(f"Cannot look inside {parent} (permission denied)." + _group_hint(path))
    raise NotRunning(
        "No system Tor control socket found (looked for " + ", ".join(DEFAULT_SOCKETS) + "). "
        "System Tor may be stopped or has no ControlSocket. TorNet never changes the system "
        "Tor configuration; use --control-socket or --control-port if it is elsewhere.")


def connect(socket_path=None, port=None):
    path, port = endpoint(socket_path, port)
    try:
        return control.connect(socket_path=path, port=port), (path or f"127.0.0.1:{port}")
    except PermissionProblem as exc:
        raise PermissionProblem(str(exc) + (_group_hint(path) if path else "")) from None


@dataclass
class SystemStatus:
    where: str
    version: str
    bootstrap: object
    listeners: list = field(default_factory=list)

    @property
    def connected(self):
        return self.bootstrap.done


def status(socket_path=None, port=None):
    ctl, where = connect(socket_path, port)
    with ctl:
        return SystemStatus(where=where, version=ctl.version(), bootstrap=ctl.bootstrap(),
                            listeners=ctl.socks_listeners())


def new_identity(socket_path=None, port=None):
    ctl, where = connect(socket_path, port)
    with ctl:
        ctl.newnym()
    return where
