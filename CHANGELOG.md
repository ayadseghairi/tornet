# Changelog

## 3.0.0rc1 (2026-12-27): release candidate

A pre-release for testing; 2.2.2 stays the stable version. Install it with
`pipx install python-tornet==3.0.0rc1`.

Breaking changes:

- Python 3.11 or newer. Packaging moved to `pyproject.toml`; new dependency
  `stem==1.8.2` for Tor's control protocol.
- TorNet now runs its own Tor ("managed mode": its own data directory,
  SOCKS on `127.0.0.1:9350` by default, never 9050). It no longer runs
  `sudo` or `systemctl`, and never touches the system Tor service.
- New commands: `start`, `stop`, `status`, `identity new`, `ip`, `rotate`,
  `diagnose`, `bridge add|list|remove|clear`.
- `start` reports CONNECTED only at bootstrap 100%. Otherwise it reports
  NOT CONNECTED and stops the Tor it started.
- "Change IP" is now `SIGNAL NEWNYM`, not a service reload. The exit IP may
  stay the same.
- The 2.x functions and options still work on top of managed mode and print
  deprecation warnings. `--auto-fix` only prints install commands.
- The Docker files are replaced by a `Containerfile` for rootless Podman.
- The test suite is no longer published.

New:

- System mode (`status --system`, `identity new --system`): read-only use
  of a running system Tor through its control socket.
- `tornet diagnose`: local checks, safe to paste into a bug report.
- Upstream proxies: `--proxy socks5://[USER@]IP:PORT` or
  `http://[USER@]IP:PORT`, with the password from a prompt or a 0600 file.
- Bridges with Lyrebird: obfs4 and meek_lite (also through a proxy), and
  Snowflake without a proxy. WebTunnel, Snowflake through a proxy, and every
  untested combination are refused.
- Rootless Podman container (`tornet start --container`).
- With bridges or a proxy on another machine, Tor logs errors only, and its
  log is cleared at every start: Tor 0.4.9.18 wrote bridge addresses into
  its notice log despite `SafeLogging 1`.

What was tested, and what was not: the status table in the README and the
test records E1–E4 in `docs/tor-reference.md`.

## 2.2.2 (2026-12-27): security hotfix

This release fixes problems that could reveal your real IP address, leak
DNS lookups outside Tor, expose an open proxy, or stop services and
processes you did not ask TorNet to touch. **If you use 2.2.1 or earlier,
upgrade to 2.2.2** (`pip install --upgrade python-tornet`; Python 3.7 or
newer).

### Security fixes

1. **`--ip` could reveal your real IP address.** When no `tor` process was
   found, `tornet --ip` and `get_current_ip()` fetched the address directly,
   without Tor, and printed your real IP. They now only go through Tor. If
   Tor cannot be used, `get_current_ip()` returns `None` and `tornet --ip`
   exits with code 12 and prints no address.
2. **DNS leak.** Requests used `socks5://`, so hostnames were resolved by
   your local resolver, outside Tor. They now use `socks5h://`, which has
   Tor resolve them. The README and website `curl` examples now use
   `--socks5-hostname`.
3. **Proxy environment variables could redirect traffic.** With requests'
   default behaviour, `HTTPS_PROXY` in the environment replaced the Tor
   proxy. TorNet now uses a session with `trust_env=False` and ignores
   `HTTP(S)_PROXY`, `ALL_PROXY` and `NO_PROXY`.
4. **Clear-text request to google.com on every start.** TorNet fetched
   `http://www.google.com` directly, outside Tor, to check connectivity.
   On a censored network that is a visible signal. Removed.
5. **Ctrl+C and `--stop` stopped system Tor and killed unrelated processes.**
   They ran `systemctl stop tor`, cutting off every other program using
   system Tor, and `pkill -f tornet`, which kills any process whose command
   line contains "tornet" (for example an editor open in a `tornet`
   folder). Ctrl+C now only exits. See the behaviour changes below for
   `--stop`.
6. **The Docker image was an open SOCKS proxy.** It listened with
   `SocksPolicy accept *`, and docker-compose published port 9050 on all
   host interfaces. The port is now published on `127.0.0.1` only, and
   `SocksPolicy` accepts only localhost and the compose subnet, then rejects
   everything else.

### Behaviour changes

- **`--stop` no longer stops system Tor.** It only stops TorNet rotation
  loops started by the same user with 2.2.2 or later. To stop the Tor
  service, run `sudo systemctl stop tor` yourself.
  - Each loop writes a private PID file (PID and process start time) in
    `$XDG_RUNTIME_DIR/tornet/`, or `~/.local/state/tornet/` if that is not
    set. `--stop` signals a PID only if its start time, owner and command
    line still match, so a PID reused by another program is never signalled.
  - Loops started by 2.2.1 or earlier have no PID file. Stop them with
    Ctrl+C in their terminal (in 2.2.1 that also stops system Tor), or
    `kill <pid>`.
- **Ctrl+C no longer stops Tor**, and exits with code 130.
- **`tornet --ip` exits with code 12** when Tor cannot be reached, instead of
  showing your real IP.
- **No connectivity check at start.** If Tor cannot connect, the IP checks
  fail and report it.
- **TorNet ignores proxy environment variables** (see fix 3).
- **Docker is unsupported in 2.2.2.** The container now runs a plain Tor
  SOCKS proxy as the `debian-tor` user. It no longer runs the rotation
  loop: that loop calls `systemctl`/`service`, which the image does not
  have, so it could not work there. The old Dockerfile ran `apt-get` on an
  Alpine base image, so it could not build either. (Both conclusions come
  from reading the files; the old image was not rebuilt.) See DOCKER.md.
- **Python 3.7 or newer is required** (`python_requires >=3.7`). Python 3.6
  is not supported: TorNet calls `subprocess.run(capture_output=...)`,
  which needs Python 3.7, so starting a rotation run on 3.6 failed with a
  `TypeError` in 2.2.1 too. On Python 3.6, pip will not install 2.2.2 and
  will pick 2.2.1 or earlier instead, which have the problems fixed here:
  do not use TorNet on Python 3.6.
- **Package metadata:** the distribution name is `python-tornet`, matching
  PyPI. The version comes from one place (`tornet/_version.py`). The OS
  classifier is now `POSIX :: Linux`.

### Other changes

- `from tornet import ma_ip` works again. The README and website documented
  it, but it raised `ImportError`. It is the same function as
  `get_current_ip()`.
- If the Tor service fails to start, TorNet now says so, instead of
  printing "Tor service started". `initialize_environment()` returns
  whether the start command succeeded. The start message no longer says
  the proxy is "for anonymity".
- Removed `tornet/utils.py`, an unused helper that installed pip,
  requests and tor with sudo (including `sudo pip install --upgrade pip`
  into the system Python) when run directly. Nothing imported it.
- `--stop` no longer crashes if a loop exits and removes its PID file while
  `--stop` is running.
- Removed `tornet/test_sample.py`: it was a script that, if collected by
  pytest, would start Tor with sudo and loop forever. Added a real test
  suite under `tests/`; the sdist ships it complete.

### Known limits (not changed in 2.2.2; planned for 3.0)

- `initialize_environment()` and the CLI rotation loop still start and
  reload the **system** Tor service through sudo.
- "Changing IP" still uses `systemctl reload tor` (SIGHUP), not a NEWNYM
  request on a control port. The exit IP may not change. Nothing checks
  that Tor has finished bootstrapping.
- `--auto-fix` still installs packages without asking again, once you pass
  the flag.
- `--stop` only works in the same PID namespace as the loop. Run from
  outside (for example on the host, for a loop inside a container or
  sandbox), it sees a PID that does not match, does not signal anything,
  and removes that loop's PID file as stale. That loop must then be
  stopped with Ctrl+C or `kill`.
- Only traffic from applications configured to use the SOCKS port
  (`127.0.0.1:9050`) goes through Tor. Everything else connects directly.
  TorNet does not make you anonymous, and changing exit IPs does not by
  itself increase anonymity.

### Tested

Everything below was run on Linux (Fedora, kernel 7.3) before release.

- **Test suite** (51 tests):
  - CPython 3.8.20, 3.9.25, 3.10.22, 3.11.18, 3.12.16, 3.13.18, 3.14.11 and
    3.15.3: 51 passed, none skipped.
  - CPython 3.7.17 (`python:3.7-slim` container): 49 passed, 2 skipped (no
    `importlib.metadata` before 3.8; one test cannot run as root).
  - CPython 3.6 is not supported: pip 21.2.4 on Python 3.6.15 refuses to
    install both the 2.2.2 wheel and sdist ("requires a different Python").
- **Packaging:** sdist and wheel built with `python -m build`, `twine check`
  passed for both, and the wheel installed in a clean virtualenv. The suite
  passed against the installed wheel with no repository source on the path.
- **Real Tor (0.4.9.18, run as a normal user on 127.0.0.1:9050):**
  `--ip` with Tor running printed an address that check.torproject.org
  confirmed is a Tor exit. With Tor stopped it exited 12 and printed no
  address. A two-cycle rotation run, Ctrl+C on a running loop (exit 130,
  PID file removed, Tor left running), and `--stop` (stopped the loop with
  SIGTERM, Tor left running) all behaved as described.
  - `sudo` was replaced by a stub that logs and refuses, so these runs
    did not exercise the `systemctl start` / `reload tor` steps.
- **Real rotation with system Tor (run by the maintainer):** TorNet started
  the system Tor service, printed three different exit IPs, and reported
  no errors. A reload is still not a new-identity request and nothing
  checks it, so a different IP on every cycle is not guaranteed.
- **Network capture:** each run above ran in its own network namespace
  whose only route out was the forwarded Tor port. Traffic was captured on
  every interface inside the namespace, including loopback. The host's
  systemd-resolved and D-Bus sockets were hidden, so any name lookup would
  have shown up as DNS packets; a positive control confirmed that DNS
  lookups and outbound TCP are captured. Result: TorNet sent **nothing**
  except TCP to 127.0.0.1:9050, and **no DNS**. On the host loopback, every
  SOCKS5 request carried a hostname (`api.ipify.org`) for Tor to resolve,
  and none carried a pre-resolved IP.
- **Docker:** the image was built and its SOCKS policy tested with Podman
  6.2.1 only. Not verified: reaching the port from the host through
  Docker's `127.0.0.1` publish.
