# TorNet 3.0 requirements

Requirements for TorNet 3.0. Each one has an ID used in tests and commits.
Safety requirements come from the threat model
([threat-model.md](threat-model.md)); others come from user reports.

## From GitHub issues

### Issue #9: "Having trouble connecting to the Tor network" with no explanation

Source: <https://github.com/ayadseghairi/tornet/issues/9> (open; read 2026-12-27).

What users reported: TorNet printed "Tor service started" and then repeated
"Having trouble connecting to the Tor network" with no reason. Running with
`sudo` did not help. One user installed TorNet from the AUR; replies
suggested different install methods.

| ID | Requirement |
|----|-------------|
| R9.1 | `start` waits for Tor's bootstrap and shows its progress: the percentage, and Tor's own tag and summary. |
| R9.2 | If bootstrap stalls or fails, TorNet shows Tor's most recent bootstrap warning (`WARNING`, `REASON`, `RECOMMENDATION`), with `HOST` and `HOSTADDR` redacted (see threat model G4). It suggests concrete next steps, for example `tornet diagnose`, or adding bridges if the network blocks Tor. |
| R9.3 | `start` has a configurable timeout. When it expires, TorNet prints NOT CONNECTED with the last bootstrap phase and exits with a non-zero code. It never reports success before bootstrap 100. |
| R9.4 | `tornet diagnose` checks, without contacting the network: the `tor` binary and its version; Lyrebird, if bridges are configured; whether a managed instance is running and responding on its control socket; port conflicts on the configured SOCKS port; file and directory permissions; and the current bootstrap phase. Every check prints what it found and what to do. |
| R9.5 | TorNet never needs to be run with `sudo`, and no documentation or message tells the user to run it with `sudo`. Managed mode runs as the normal user. |
| R9.6 | The README lists the supported ways to install TorNet. It says that packages from other channels, such as the AUR, are maintained separately and may be older. **Not verified:** who maintains the AUR package and which version it ships. |

### Issue #10: `pip install` fails with "externally-managed-environment"

Source: <https://github.com/ayadseghairi/tornet/issues/10> (open; read 2026-12-27).

What users reported: `sudo pip install` failed on a Debian-based system with
the PEP 668 "externally-managed-environment" error. The suggested workaround
in the thread was `--break-system-packages`. PEP 668 says that option "should
not be enabled by default and should carry some connotation that its use is
risky" (S16).

| ID | Requirement |
|----|-------------|
| R10.1 | The recommended install method is `pipx install python-tornet`. pipx "installs and runs end-user Python applications in isolated environments" (S17). A virtual environment is documented as the alternative. |
| R10.2 | No documentation, message or issue reply from the project recommends `--break-system-packages`, `sudo pip`, or installing into the system Python. |
| R10.3 | TorNet never runs `pip` or `ensurepip` itself. `--auto-fix` is removed or replaced by a command that **prints** the install commands for missing system packages (`tor`, `lyrebird`) and runs nothing. |
| R10.4 | The 3.0 package (pyproject-based, Python 3.11 or newer) installs and runs with `pipx` and in a plain virtual environment. Both are checked before release. |

### Issue #15: errors on Windows 11 about a missing "signal" package

Source: <https://github.com/ayadseghairi/tornet/issues/15> (closed; read 2026-12-27).

What users reported: on Windows 11, `tornet --ip` failed. The error led the
user to install an unrelated PyPI package called "python-signal", which did
not help. The maintainer replied that TorNet does not support Windows.

| ID | Requirement |
|----|-------------|
| R15.1 | On a platform other than Linux, the `tornet` command exits at once with a clear message ("TorNet 3.0 supports Linux only") and a non-zero exit code, with no traceback. |
| R15.2 | On a platform other than Linux, importing the library works, but any operation raises a documented `UnsupportedPlatformError` with the same message. |
| R15.3 | The README states near the top that TorNet supports Linux only, and the package classifiers say so too. |
| R15.4 | No error message suggests installing extra Python packages. The README says that `pip` or `pipx` installs every Python dependency automatically, and warns that look-alike packages (such as "python-signal") are unrelated to TorNet. |
| R15.5 | Platform-specific code (process control, signals, file paths and permissions) sits behind small interfaces, so Windows or macOS support could be added later without changing the rest. |

## Safety requirements (from the 3.0 mission and threat model)

| ID | Requirement | Threat model |
|----|-------------|--------------|
| RS1 | Fail closed: never fall back to a direct connection. | G1 |
| RS2 | Report CONNECTED only at bootstrap phase 100. | G1 |
| RS3 | TorNet's own requests resolve DNS through Tor (`socks5h`) and ignore proxy environment variables. | G2 |
| RS4 | SOCKS on `127.0.0.1` only (the only exception is inside the Podman container, see RC3). Control on a Unix socket or loopback only, with SAFECOOKIE authentication. | G3 |
| RS5 | Never log or print bridge lines, passwords, cookies or the user's real IP. Redact `HOST`/`HOSTADDR` in bootstrap warnings. | G4 |
| RS6 | Configuration and data: directories 0700, files 0600, refused if owned by another user or too permissive. | G5 |
| RS7 | Never stop, restart or reconfigure system Tor. Managed mode uses its own DataDirectory and a fixed, configurable SOCKS port that is never 9050, and fails with a clear message if the port is taken. | G6 |
| RS8 | Never install packages, run `pip`, use `sudo`, or change system files without explicit consent. | G6 |
| RS9 | No telemetry, analytics, update checks or automatic crash uploads. | G7 |
| RS10 | If bridges are configured but cannot be used (Lyrebird missing, invalid line), refuse to start. Never connect directly instead. | G1, section 5 |
| RS11 | Never promise anonymity or guaranteed circumvention, in code, docs or the website. | G8 |
| RS12 | Keep the 2.x public API (`ma_ip`, `get_current_ip`, `change_ip`, `initialize_environment`, `change_ip_repeatedly`) working through 3.x with a `DeprecationWarning` and a documented migration path. `initialize_environment()` starts a managed instance. | — |

## Scope of 3.0.0

Changed by the maintainer on 2026-12-27. TorNet 3.0.0 includes:

- managed mode: TorNet's own Tor process
- system mode: using an already-running system Tor, read-only
- `diagnose`
- upstream proxies: SOCKS5, and HTTP CONNECT (Tor's `HTTPSProxy`), each with an optional user name and password
- bridges: obfs4, Snowflake, WebTunnel and meek_lite, through Lyrebird
- a rootless Podman container

Out of scope: Windows, macOS, a GUI, conjure and other transports, IPv6
proxies.

A requirement says what TorNet must do. It is not a claim that it works.
What works is recorded only in the test results (README and CHANGELOG).

## Core and managed mode

| ID | Requirement |
|----|-------------|
| RM1 | `tornet start` starts TorNet's own Tor with its own DataDirectory, a SOCKS port on `127.0.0.1` (default 9350, configurable, never 9050), a control socket in a 0700 directory, and `CookieAuthentication 1`. |
| RM2 | Tor gets its whole configuration on standard input (`tor -f -`, S1 line 70), with an empty defaults file. It never reads `/etc/tor/torrc`. Without this, Tor read the system torrc in the Step 0 review and tried to create `/run/tor/control`. No torrc containing secrets is written to disk. |
| RM3 | Values that can contain user input (proxy user name and password, bridge arguments) are written as quoted, C-escaped torrc values (S1, "THE CONFIGURATION FILE FORMAT"). Control characters, including newlines, are refused. |
| RM4 | If the SOCKS port is taken, `start` fails with a message naming the port and the setting that changes it. |
| RM5 | `start` reports CONNECTED only at bootstrap 100. On timeout or failure it prints NOT CONNECTED with the reason, stops the Tor process it started, and exits non-zero. |
| RM6 | `status`, `stop` and `identity new` run as separate processes. They find the instance through a 0600 state file in `$XDG_RUNTIME_DIR/tornet` (no secrets in it), check that the PID is alive, owned by the user, has the recorded start time and command line, and answer on the recorded control socket. Otherwise the state is stale: it is removed and nothing is signalled. |
| RM7 | `stop` sends `SIGNAL SHUTDOWN` to TorNet's own instance only. If the control socket does not answer but the PID passes RM6, it sends SIGTERM to that PID. Never by process name. |
| RM8 | `identity new` sends `SIGNAL NEWNYM` and reports what Tor answered. It never promises a new exit IP. |
| RM9 | `start --foreground` stays attached and stops Tor on Ctrl+C or SIGTERM (used by the container). |

## System mode

| ID | Requirement |
|----|-------------|
| RY1 | `--system` makes `status` and `identity new` use the system Tor's control socket (default `/run/tor/control`) or a loopback control port given by the user. |
| RY2 | SAFECOOKIE only, with the cookie path taken from PROTOCOLINFO. If the user cannot read the socket or cookie, TorNet explains why (on Fedora the `toranon` group, on Debian `debian-tor`) and prints the command for the user to run. It runs nothing. |
| RY3 | In system mode TorNet never sends `SETCONF`, `SAVECONF`, `SIGNAL RELOAD/HUP`, `SHUTDOWN` or `HALT`, and never runs `systemctl`. The only signal it sends is NEWNYM, on request. `start` and `stop` with `--system` are refused with an explanation. |
| RY4 | Proxies and bridges apply to managed mode only. |

## Diagnose

| ID | Requirement |
|----|-------------|
| RD1 | `tornet diagnose` runs local checks only: OS, Python, the `tor` binary and version, Lyrebird and the transports it really supports (RB4), file and directory permissions, the managed instance (running, stale, bootstrap phase), the SOCKS port, and the system Tor control socket and its permissions. |
| RD2 | `tornet diagnose --network` also asks `https://check.torproject.org/api/ip` whether traffic arrives from Tor, through the running instance's SOCKS port with `socks5h` only. Never directly. |
| RD3 | The output contains no bridge lines, no proxy passwords and no real IP address, so it can be pasted into a bug report. |

## Upstream proxies

Tor's `Socks5Proxy` (S1 line 999) and `HTTPSProxy` (S1 line 669) send all of
Tor's connections through a proxy. This MAY help when Tor is blocked but the
proxy is reachable. It is not guaranteed. See the threat model for what a
proxy does not hide.

| ID | Requirement |
|----|-------------|
| RP1 | `tornet start --proxy socks5://[USER@]IP:PORT` or `--proxy http://[USER@]IP:PORT`. Managed mode only. |
| RP2 | `http://` means Tor's `HTTPSProxy`, which sends HTTP CONNECT over **plain** TCP. `https://` is refused with an explanation, because Tor does not encrypt the connection to the proxy and the name would suggest it does. `socks5h`, `socks4`, `socks4a` and unknown schemes are refused. |
| RP3 | A password in the URL is refused without repeating the URL. The password comes from `--proxy-password-file FILE` (a regular file owned by the user, mode 0600 or 0400) or an interactive prompt. It is never accepted on the command line, never written to TorNet's files, never logged, and reaches Tor only on Tor's standard input (RM2). |
| RP4 | How the password reaches Tor is documented. Tor's control interface can return it to anyone holding the control cookie (`GETCONF`). When a transport is used, Tor passes the proxy to Lyrebird in the `TOR_PT_PROXY` environment variable, password included (pt-spec, configuration-environment). The user and root can read that variable. |
| RP5 | SOCKS5 user name and password: 1–255 characters each (S1 line 1006). HTTP: the user name must not contain `:`. No control characters in either. |
| RP6 | HOST must be an IPv4 literal (Tor resolves hostnames outside Tor, E1). Not `0.0.0.0`, not multicast, not broadcast. The port is required, 1–65535. |
| RP7 | The proxy must not be a Tor SOCKS port on this machine: TorNet's own SOCKS port, 9050 (the tor service) or 9150 (Tor Browser), on a loopback address or TorNet's listen address. Tor through Tor is refused. For a proxy on another machine TorNet cannot know what listens on a port, so remote addresses are not checked. |
| RP8 | Fail closed: the proxy is in Tor's configuration from the first moment, and Tor is never started or retried without it. Timeouts and errors follow RM5. |
| RP9 | Only proxy and transport combinations that reached bootstrap 100% in a capture test are allowed. All others are refused with a message saying they are not supported. |

## Bridges

| ID | Requirement |
|----|-------------|
| RB1 | `tornet bridge add` reads bridge lines from standard input or `--file`, never from the command line, so they do not appear in `ps` or in shell history. `bridge list` shows them masked. `bridge remove N` and `bridge clear` exist. They are stored in a 0600 file. |
| RB2 | Supported transports: `obfs4`, `snowflake`, `webtunnel`, `meek_lite`. Each line is checked for shape (transport, `IP:PORT`, optional 40-hex fingerprint, `key=value` arguments, plus the arguments each transport requires). Other lines are refused. |
| RB3 | If bridges are configured, `start` uses them (`UseBridges 1`) and never connects directly. Connecting directly needs an explicit `--no-bridges`. |
| RB4 | Before starting, TorNet asks the Lyrebird binary which transports it supports, using the pluggable transport protocol (`TOR_PT_CLIENT_TRANSPORTS`, with the reply `CMETHOD` / `CMETHOD-ERROR` / `CMETHODS DONE`, pt-spec ipc). If a needed transport is missing, it refuses with a message naming the transport and how to get a newer Lyrebird. It never downloads anything. |
| RB5 | A transport is called working only after a real bootstrap to 100% with a capture of what leaves the machine, DNS included. Otherwise it is marked "experimental, not verified". |
| RB6 | With bridges and a password-protected upstream proxy, the proxy user name and password are percent-encoded in the torrc, because Tor puts them into `TOR_PT_PROXY` (an RFC 3986 URI) without encoding them (E3b). Without bridges they are written unchanged. |
| RB7 | WebTunnel stays refused until a WebTunnel bridge reaches bootstrap 100% in the capture test (RB5). |

## Podman container

| ID | Requirement |
|----|-------------|
| RC1 | A `Containerfile` for rootless Podman runs `tornet start --foreground` as a non-root user. There is no Docker wording. |
| RC2 | The documented `podman run` publishes the SOCKS port on `127.0.0.1` only. |
| RC3 | Inside the container Tor must listen on the container's interface for the published port to reach it. That listener is restricted with `SocksPolicy` to the addresses the test showed Podman uses, plus `reject *`. TorNet allows a non-loopback SOCKS address only when it runs in a container. |
| RC4 | A health check reports healthy only at bootstrap 100. |
