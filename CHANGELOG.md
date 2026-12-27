# Changelog

## 2.2.2 (unreleased): security hotfix

Upgrade recommended. This release fixes problems that could reveal your real
IP address, leak DNS lookups outside Tor, expose an open proxy, or stop
services and processes you did not ask TorNet to touch.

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
- **Package metadata:** the distribution name is `python-tornet`, matching
  PyPI. The version comes from one place (`tornet/_version.py`). The OS
  classifier is now `POSIX :: Linux`.

### Other changes

- `from tornet import ma_ip` works again. The README and website documented
  it, but it raised `ImportError`. It is the same function as
  `get_current_ip()`.
- Removed `tornet/test_sample.py`: it was a script that, if collected by
  pytest, would start Tor with sudo and loop forever. Added a real test
  suite under `tests/`.

### Known limits (not changed in 2.2.2; planned for 3.0)

- `initialize_environment()` and the CLI rotation loop still start and
  reload the **system** Tor service through sudo.
- "Changing IP" still uses `systemctl reload tor` (SIGHUP), not a NEWNYM
  request on a control port. The exit IP may not change. Nothing checks
  that Tor has finished bootstrapping.
- `--auto-fix` still installs packages without asking again, once you pass
  the flag.
- Only traffic from applications configured to use the SOCKS port
  (`127.0.0.1:9050`) goes through Tor. Everything else connects directly.
  TorNet does not make you anonymous, and changing exit IPs does not by
  itself increase anonymity.

### Tested

- The test suite ran on **CPython 3.15.3 only** (Linux, requests 2.34.2,
  PySocks 1.7.1, pytest 9.2.0, PyYAML 6.0.5).
- `python_requires` still says `>=3.6`, unchanged from 2.2.1, but **no
  other Python version was tested**. 3.0 will require Python 3.11 or newer.
- Docker: the image was built and its SOCKS policy tested with Podman 6.2.1
  only. Reaching the port from the host through Docker was not tested.
