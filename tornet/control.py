"""Tor control protocol behind a small interface (decision record 0001).

Only this module imports Stem. Connections are limited to a Unix socket or
a loopback TCP port, and authentication is SAFECOOKIE only: never the
deprecated COOKIE method, never "no authentication", never passwords.
"""

import ipaddress
import os
import re
import warnings
from dataclasses import dataclass

from .errors import ControlError, PermissionProblem

_KV = re.compile(r'(\w+)=("(?:[^"\\]|\\.)*"|\S+)')


@dataclass
class Bootstrap:
    severity: str
    progress: int
    tag: str
    summary: str
    warning: str = None
    reason: str = None
    recommendation: str = None
    count: int = None

    @property
    def done(self):
        return self.progress >= 100 and self.tag == "done"


def _unquote(value):
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return re.sub(r"\\(.)", r"\1", value[1:-1])
    return value


def parse_bootstrap(text):
    """Parse 'NOTICE BOOTSTRAP PROGRESS=.. TAG=.. SUMMARY=".." ...' from
    GETINFO status/bootstrap-phase (control spec, commands: GETINFO)."""
    text = text.strip()
    parts = text.split(None, 2)
    if len(parts) < 2 or parts[1] != "BOOTSTRAP":
        raise ControlError("Tor returned an unexpected bootstrap status.")
    fields = {k: _unquote(v) for k, v in _KV.findall(parts[2] if len(parts) > 2 else "")}
    try:
        progress = int(fields.get("PROGRESS", ""))
    except ValueError:
        raise ControlError("Tor returned an unexpected bootstrap status.") from None
    count = fields.get("COUNT")
    return Bootstrap(
        severity=parts[0], progress=progress, tag=fields.get("TAG", ""),
        summary=fields.get("SUMMARY", ""), warning=fields.get("WARNING"),
        reason=fields.get("REASON"), recommendation=fields.get("RECOMMENDATION"),
        count=int(count) if count and count.isdigit() else None)


class ControlClient:
    """What TorNet needs from Tor's control protocol."""

    def bootstrap(self):
        raise NotImplementedError

    def socks_listeners(self):
        raise NotImplementedError

    def pid(self):
        raise NotImplementedError

    def version(self):
        raise NotImplementedError

    def newnym(self):
        raise NotImplementedError

    def shutdown(self):
        raise NotImplementedError

    def close(self):
        raise NotImplementedError

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def check_endpoint(socket_path=None, host=None, port=None):
    if (socket_path is None) == (port is None):
        raise ControlError("Give either a control socket path or a control port.")
    if socket_path is not None:
        if not os.path.isabs(str(socket_path)):
            raise ControlError("The control socket path must be absolute.")
        return
    try:
        ip = ipaddress.ip_address(host or "127.0.0.1")
    except ValueError:
        raise ControlError("The control port host must be an IP address.") from None
    if not ip.is_loopback:
        raise ControlError("TorNet only uses a control port on a loopback address (127.0.0.1 or ::1).")
    if not (isinstance(port, int) and 0 < port < 65536):
        raise ControlError("Invalid control port.")


def connect(socket_path=None, host=None, port=None):
    """Connect and authenticate with SAFECOOKIE. Returns a ControlClient."""
    check_endpoint(socket_path, host, port)
    return StemControlClient(socket_path=socket_path, host=host or "127.0.0.1", port=port)


class StemControlClient(ControlClient):
    def __init__(self, socket_path=None, host="127.0.0.1", port=None):
        import stem
        import stem.connection
        import stem.control
        import stem.socket
        self._stem = stem
        where = str(socket_path) if socket_path else f"{host}:{port}"
        try:
            if socket_path:
                sock = stem.socket.ControlSocketFile(str(socket_path))
            else:
                sock = stem.socket.ControlPort(host, port)
        except stem.SocketError as exc:
            text = str(exc)
            if "Permission denied" in text:
                raise PermissionProblem(f"Permission denied on Tor's control socket {where}.") from None
            raise ControlError(f"Cannot connect to Tor's control interface at {where}.") from None
        try:
            info = stem.connection.get_protocolinfo(sock)
            if stem.connection.AuthMethod.SAFECOOKIE not in info.auth_methods:
                raise ControlError(
                    f"Tor at {where} does not offer SAFECOOKIE authentication; "
                    "TorNet only uses SAFECOOKIE (set CookieAuthentication 1).")
            cookie = info.cookie_path
            if not cookie:
                raise ControlError(f"Tor at {where} did not say where its cookie is.")
            try:
                size = os.stat(cookie).st_size
            except PermissionError:
                raise PermissionProblem(f"Permission denied reading Tor's cookie {cookie}.") from None
            except OSError:
                raise ControlError(f"Tor's cookie file {cookie} is missing.") from None
            if size != 32:  # control spec: MUST NOT use a non-32-byte cookie
                raise ControlError(f"Tor's cookie file {cookie} is not 32 bytes; refusing it.")
            try:
                stem.connection.authenticate_safecookie(sock, cookie, False)
            except stem.connection.UnreadableCookieFile:
                raise PermissionProblem(f"Permission denied reading Tor's cookie {cookie}.") from None
            except stem.connection.AuthenticationFailure as exc:
                raise ControlError(f"Tor refused SAFECOOKIE authentication at {where}.") from exc
            with warnings.catch_warnings():
                # Stem 1.8.2 calls the deprecated Thread.setDaemon() (Python 3.10+).
                warnings.filterwarnings("ignore", "setDaemon", DeprecationWarning)
                self._ctl = stem.control.Controller(sock, is_authenticated=True)
        except BaseException:
            sock.close()
            raise

    def _getinfo(self, key):
        try:
            return self._ctl.get_info(key)
        except self._stem.ControllerError as exc:
            raise ControlError(f"Tor did not answer GETINFO {key}.") from exc

    def bootstrap(self):
        return parse_bootstrap(self._getinfo("status/bootstrap-phase"))

    def socks_listeners(self):
        raw = self._getinfo("net/listeners/socks")
        return [_unquote(x) for x in raw.split()]

    def pid(self):
        return int(self._getinfo("process/pid"))

    def version(self):
        return self._getinfo("version").split()[0]

    def newnym(self):
        try:
            self._ctl.signal(self._stem.Signal.NEWNYM)
        except self._stem.ControllerError as exc:
            raise ControlError("Tor refused SIGNAL NEWNYM.") from exc

    def shutdown(self):
        try:
            self._ctl.signal(self._stem.Signal.SHUTDOWN)
        except self._stem.SocketClosed:
            pass  # control spec: Tor may close the socket instead of replying
        except self._stem.ControllerError as exc:
            raise ControlError("Tor refused SIGNAL SHUTDOWN.") from exc

    def close(self):
        try:
            self._ctl.close()
        except Exception:
            pass
