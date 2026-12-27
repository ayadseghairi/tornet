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
| RS4 | SOCKS on `127.0.0.1` only. Control on a Unix socket or loopback only, with SAFECOOKIE authentication. | G3 |
| RS5 | Never log or print bridge lines, passwords, cookies or the user's real IP. Redact `HOST`/`HOSTADDR` in bootstrap warnings. | G4 |
| RS6 | Configuration and data: directories 0700, files 0600, refused if owned by another user or too permissive. | G5 |
| RS7 | Never stop, restart or reconfigure system Tor. Managed mode uses its own DataDirectory and a fixed, configurable SOCKS port that is never 9050, and fails with a clear message if the port is taken. | G6 |
| RS8 | Never install packages, run `pip`, use `sudo`, or change system files without explicit consent. | G6 |
| RS9 | No telemetry, analytics, update checks or automatic crash uploads. | G7 |
| RS10 | If bridges are configured but cannot be used (Lyrebird missing, invalid line), refuse to start. Never connect directly instead. | G1, section 5 |
| RS11 | Never promise anonymity or guaranteed circumvention, in code, docs or the website. | G8 |
| RS12 | Keep the 2.x public API (`ma_ip`, `get_current_ip`, `change_ip`, `initialize_environment`, `change_ip_repeatedly`) working through 3.x with a `DeprecationWarning` and a documented migration path. `initialize_environment()` starts a managed instance. | — |
