"""Pluggable transports through Lyrebird (requirements RB2–RB4).

Which transports the installed binary really supports is asked with the
pluggable-transport protocol itself (pt-spec, "IPC"): the binary is started
with TOR_PT_CLIENT_TRANSPORTS listing what we want and answers with one
CMETHOD line per supported transport, then CMETHODS DONE. Per the spec,
unknown transports produce no CMETHOD-ERROR, they are simply left out.
The probe makes no network connection of its own (checked by capture in
docs/tor-reference.md) and the binary is stopped right after.
"""

import os
import shutil
import subprocess
import tempfile
import time

from .errors import TransportUnavailable

TRANSPORTS = ("obfs4", "snowflake", "webtunnel", "meek_lite")
NAMES = ("lyrebird",)


def find(configured=None):
    if configured:
        path = os.path.abspath(os.path.expanduser(configured))
        if not (os.path.isfile(path) and os.access(path, os.X_OK)):
            raise TransportUnavailable(f"The configured Lyrebird binary {path} does not exist or is not executable.")
        return path
    for name in NAMES:
        found = shutil.which(name)
        if found:
            return os.path.realpath(found)
    raise TransportUnavailable(
        "Bridges need Lyrebird, which was not found. TorNet does not download or install it. "
        "Install it from your distribution if it has a package (for example: sudo apt install "
        "lyrebird), or set pt_binary in TorNet's settings to a Lyrebird you trust, for example "
        "the one in the Tor Expert Bundle from torproject.org after checking its signature.")


def probe(binary, wanted=TRANSPORTS, timeout=10):
    """Return the set of transports in wanted that binary supports."""
    with tempfile.TemporaryDirectory(prefix="tornet-pt-") as state:
        env = {"PATH": "/usr/bin:/bin", "HOME": state,
               "TOR_PT_MANAGED_TRANSPORT_VER": "1",
               "TOR_PT_CLIENT_TRANSPORTS": ",".join(wanted),
               "TOR_PT_STATE_LOCATION": os.path.join(state, "pt_state"),
               "TOR_PT_EXIT_ON_STDIN_CLOSE": "1"}
        try:
            proc = subprocess.Popen([binary], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, text=True, cwd=state)
        except OSError as exc:
            raise TransportUnavailable(f"Could not run {binary}: {exc.strerror}.") from None
        found, version = set(), None
        deadline = time.monotonic() + timeout
        try:
            os.set_blocking(proc.stdout.fileno(), True)
            while time.monotonic() < deadline:
                line = proc.stdout.readline()
                if not line:
                    break
                words = line.split()
                if not words:
                    continue
                if words[0] == "CMETHOD" and len(words) >= 2:
                    found.add(words[1])
                elif words[0] == "STATUS" and "TYPE=version" in words:
                    version = next((w.split("=", 1)[1].strip('"') for w in words if w.startswith("VERSION=")), None)
                elif words[0] == "CMETHODS" and words[1:2] == ["DONE"]:
                    break
                elif words[0] in ("ENV-ERROR", "VERSION-ERROR"):
                    raise TransportUnavailable(f"{binary} refused the transport protocol ({words[0]}).")
        finally:
            try:
                proc.stdin.close()
            except OSError:
                pass
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        return found & set(wanted), version


def require(binary, needed):
    supported, version = probe(binary, sorted(needed))
    missing = sorted(set(needed) - supported)
    if missing:
        raise TransportUnavailable(
            f"The installed transport binary ({binary}{', version ' + version if version else ''}) "
            f"does not support: {', '.join(missing)}. TorNet will not connect without it and does "
            "not download anything. Install a newer Lyrebird (Snowflake needs 0.5.0 or newer, "
            "WebTunnel 0.2.0 or newer), or remove those bridges.")
    return version
