# TorNet

> **This README describes TorNet 3.0.0rc1, a release candidate (a
> pre-release for testing).** The stable version is **2.2.2**: a plain
> `pipx install python-tornet` still installs 2.2.2, because pip skips
> pre-releases unless you ask for one. To try the release candidate:
> `pipx install python-tornet==3.0.0rc1`. For 2.2.2, see its
> [README](https://github.com/ayadseghairi/tornet/blob/v2.2.2/README.md).
> If you use 2.2.1 or earlier, upgrade: those versions can reveal your real
> IP address and leak DNS lookups.

TorNet starts, checks and stops Tor on Linux, from the command line or from
Python. It runs its own Tor process, waits until Tor is really connected,
and never falls back to a direct connection.

- Only programs you configure to use TorNet's SOCKS port, with remote DNS
  (`socks5h`), go through Tor. Everything else on your machine connects
  directly as before. TorNet is not a VPN.
- TorNet does not make you anonymous. Requesting a new identity does not
  make you anonymous either. For browsing, use Tor Browser.
- TorNet cannot guarantee that Tor connects from a censored network.

## Status of TorNet 3.0

Each feature is marked by what was actually tested.

| Feature | Status |
|---------|--------|
| `tornet start` / `status` / `stop` / `identity new` / `ip` (managed mode) | works (tested with Tor 0.4.9.18 on Fedora) |
| Fail closed: NOT CONNECTED and Tor stopped when bootstrap does not reach 100% | works (tested with no network) |
| Separate commands find the running Tor safely; stale state is removed without signalling anything | works (tested) |
| 2.x API and options (`ma_ip`, `change_ip`, `--ip`, `--interval`, ...) | works through the new managed mode, deprecated (tested) |
| System mode: `status --system`, `identity new --system` (read-only; never starts, stops or reconfigures system Tor) | works (tested against a Tor with the system layout: control socket and group-readable cookie). The real Fedora/Debian service is **not verified** (it needs your user in the `toranon`/`debian-tor` group) |
| `tornet diagnose` (local checks; `--network` asks check.torproject.org through Tor only) | works (tested) |
| Upstream proxy for a direct Tor connection: SOCKS5 or HTTP CONNECT, optional user name and password | works (tested with local test proxies and traffic capture: Tor connected only to the proxy, no DNS; wrong password or proxy down → NOT CONNECTED). Proxies on another machine and SSH tunnels: **not verified** |
| Bridges with Lyrebird: obfs4, meek_lite | works (tested with Lyrebird 0.10.0 and the Tor Expert Bundle's built-in bridges, with traffic capture), also through a SOCKS5 or HTTP CONNECT proxy, with or without a password. Not always reliable: in the final rc1 runs, 3 of 8 obfs4 starts without a proxy did not reach the built-in bridges within 300 s; each time TorNet reported NOT CONNECTED and stopped Tor |
| Bridges: Snowflake | works without a proxy (tested: a confirmed Tor exit in 3 of 4 runs, including the final run on the rc1 code; in the other, bootstrap reached 100% but the first request through Tor failed, so Snowflake can be unreliable). **Refused through any proxy**: it needs UDP, which SOCKS5 test proxies and HTTP CONNECT do not carry |
| Bridges: WebTunnel | **experimental, not verified**: refused in 3.0.0rc1 (no bridge line was available to test) |
| Rootless Podman container | works (tested with Podman 6.2.1: rootless, port on `127.0.0.1` only, other containers refused). No bridges inside the container |

## Install

TorNet needs Linux, Python 3.11 or newer, and the `tor` program from your
distribution. TorNet never installs anything itself.

```bash
sudo dnf install tor        # Fedora (or: sudo apt install tor, sudo pacman -S tor)
pipx install python-tornet==3.0.0rc1  # release candidate; in a virtual environment: pip install python-tornet==3.0.0rc1
```

Do not use `sudo pip` or `--break-system-packages`. pip and pipx install
every Python dependency TorNet needs; packages with similar names (such as
"python-signal") are unrelated to TorNet.

## Usage

```bash
tornet start              # start TorNet's own Tor; waits for bootstrap 100%
tornet status             # CONNECTED (exit 0) or NOT CONNECTED / NOT RUNNING
tornet ip                 # ask check.torproject.org, through Tor, which exit IP it sees
tornet identity new       # SIGNAL NEWNYM: new connections use new circuits
tornet rotate --interval 60 --count 10   # a new identity every 60 s, 10 times
tornet stop               # stop TorNet's own Tor
tornet diagnose           # local checks, safe to paste into a bug report
```

### System Tor

If your distribution's Tor service is already running, TorNet can report
its status and request a new identity. It never starts, stops, reloads or
reconfigures it.

```bash
tornet status --system            # uses /run/tor/control by default
tornet identity new --system
```

Your user must be allowed to read Tor's control socket and cookie. On
Fedora that is the `toranon` group, on Debian `debian-tor`; `tornet
diagnose` tells you which. An administrator can add you with
`sudo usermod -aG toranon $USER` (log out and in afterwards). TorNet never
runs this itself.

TorNet's Tor listens on `127.0.0.1:9350` by default (never 9050, so it
does not collide with a system Tor). Change it with `--socks-port` or the
`socks_port` setting. If the port is taken, `start` says so and stops.

A new identity gives new circuits for new connections. Tor may delay it,
and the exit IP may stay the same.

### Upstream proxy

If Tor is blocked but you can reach a proxy, TorNet can make Tor connect
through it. This **may** help; it is not guaranteed to get past a block.

```bash
tornet start --proxy socks5://127.0.0.1:1080
tornet start --proxy http://127.0.0.1:3128                 # HTTP CONNECT
tornet start --proxy socks5://alice@127.0.0.1:1080         # prompts for the password
tornet start --proxy socks5://alice@127.0.0.1:1080 --proxy-password-file ~/.config/tornet/proxy-pw
```

- The proxy address must be an IPv4 address with a port. Host names are
  refused, because they would be looked up outside Tor.
- If the proxy is down or rejects TorNet, Tor does **not** connect without
  it: `start` reports NOT CONNECTED and stops Tor.
- Passwords are never accepted on the command line. They come from a
  prompt or from a file that only you can read (`chmod 600`). TorNet passes
  the password to Tor on Tor's standard input, never in a file, a command
  line or TorNet's state. Anyone who can use Tor's control socket can read
  it back (GETCONF); only your user can.
- **Neither SOCKS5 nor HTTP CONNECT is encrypted.** Anyone watching the
  path to the proxy can see the user name and password, and can see that
  the traffic goes to Tor. The proxy operator sees your IP address and
  that you use Tor. A plain proxy on another machine does not hide Tor
  from network inspection. Prefer a local encrypted tunnel, for example
  `ssh -D 1080 you@server` and then
  `tornet start --proxy socks5://127.0.0.1:1080` (not tested by TorNet yet).
- `https://` proxies are refused: Tor only speaks plain HTTP CONNECT.
- A proxy that is a Tor SOCKS port on this machine is refused (TorNet's
  own port, 9050 for the tor service, 9150 for Tor Browser): Tor through
  Tor is not supported.
- Bridges through a proxy: see [Bridges](#bridges); untested combinations
  are refused.

### Bridges

Bridges may help where Tor is blocked. They are not guaranteed to work,
and a censor may still detect or block them.

```bash
tornet bridge add --file my-bridges.txt   # or paste lines on standard input
tornet bridge list                        # shown masked
tornet start                              # uses the bridges; never connects without them
tornet start --no-bridges                 # connect directly instead
tornet bridge remove 2
tornet bridge clear
```

- Bridge lines are never read from the command line, are stored in a file
  only you can read (`chmod 600`), and are removed from every message. With
  bridges, Tor logs errors only, because at its default log level Tor
  0.4.9.18 wrote bridge addresses into its log. Tor's own cache in TorNet's
  data directory still holds the bridges it used.
- Bridges need **Lyrebird**, which you install yourself: from your
  distribution if it has a package, or the one in the Tor Expert Bundle
  from torproject.org after checking its signature. Set its path with
  `pt_binary` in `~/.config/tornet/config.json` if it is not on `PATH`.
  TorNet asks Lyrebird which transports it supports and refuses to start
  if one is missing. It never downloads anything.
- **What leaves your machine outside Tor:** obfs4 connects only to the
  bridge. Without a proxy, **meek_lite and Snowflake look up host names
  with your normal DNS resolver and connect directly to their servers**
  (a CDN, the Snowflake broker, STUN servers, Snowflake volunteers) before
  Tor is connected. See the [threat model](https://github.com/ayadseghairi/tornet/blob/v3.0.0rc1/docs/threat-model.md#4a-what-each-transport-sends-outside-tor-before-tor-is-connected).
- Combinations of transport and proxy that did not pass TorNet's tests are
  refused, including every Snowflake proxy combination and WebTunnel.
- **Measured failures** (Tor 0.4.9.18, Lyrebird 0.10.0, the Tor Expert
  Bundle's built-in bridges, one test network; your results will differ):
  - obfs4 without a proxy: 3 of 8 starts in the final rc1 runs did not
    reach a bridge within 300 s (bootstrap stopped at 25-72%). The other 5
    connected in about 140 s.
  - Snowflake without a proxy: 1 of 4 runs failed. Tor reached 100%, but
    the first request through Tor did not get through (`tornet ip` now
    retries up to 3 times, through Tor only).
  - Nothing went out directly in any of these runs: with obfs4 TorNet
    reported NOT CONNECTED and stopped Tor; with Snowflake `tornet ip`
    reported the failure (exit 12).
- With bridges and a password-protected proxy, TorNet URL-encodes the user
  name and password, because Tor hands them to Lyrebird inside a URL
  without encoding them ([details](https://github.com/ayadseghairi/tornet/blob/v3.0.0rc1/docs/tor-reference.md#proxy-passwords-with-bridges-e3b)).

### Podman

```bash
podman build --format docker -t tornet .
podman run -d --name tornet -p 127.0.0.1:9350:9350 \
    -v tornet-data:/home/tornet/.local/share/tornet tornet
podman healthcheck run tornet     # exit 0 only at bootstrap 100%
curl --socks5-hostname 127.0.0.1:9350 https://check.torproject.org/api/ip
podman stop tornet
```

- Rootless: Tor runs as the unprivileged user `tornet`.
- Publish the port on `127.0.0.1` only. Inside the container Tor listens
  on the container's own address and accepts only that address, read when
  the container starts. Other containers and the LAN cannot use it (tested
  for other containers; for a LAN client only simulated).
- The image contains no Lyrebird, so bridges are refused in the container.

### Use the SOCKS port

```bash
curl --socks5-hostname 127.0.0.1:9350 https://check.torproject.org/api/ip
```

```python
import tornet

tornet.start()                    # raises tornet.TorNetError if Tor cannot connect
with tornet.session() as s:       # requests session: socks5h only, proxy env vars ignored
    print(s.get("https://check.torproject.org/api/ip", timeout=30).json())
tornet.new_identity()
tornet.stop()
```

### Exit codes

`tornet --help` lists them. The main ones: 0 success (for `status`:
CONNECTED), 5 port in use, 6 already running, 7 not running, 9 not
connected (Tor did not finish bootstrapping and was stopped).

## Files

| Path | Contents | Mode |
|------|----------|------|
| `~/.config/tornet/config.json` | optional settings: `socks_port`, `bootstrap_timeout`, `tor_binary`, `pt_binary` | 0600 |
| `~/.local/share/tornet/tor/` | Tor's data directory (also Tor's own log) | 0700 |
| `$XDG_RUNTIME_DIR/tornet/` | control socket and instance state (no secrets) | 0700 |

Tor gets its configuration on standard input, so no configuration file with
secrets is written. Tor's data directory holds Tor's state and log. It is
private to you but not encrypted.

## Migrating from 2.x

The 2.x names still work and print a `DeprecationWarning`. They will be
removed no earlier than TorNet 4.0.

| 2.x | 3.0 |
|-----|-----|
| `initialize_environment()` | `tornet.start()`; it now starts TorNet's own Tor and never touches the system Tor service or sudo |
| `ma_ip()` / `get_current_ip()` | `tornet.exit_ip()` |
| `change_ip()` | `tornet.new_identity()` (SIGNAL NEWNYM, not a service reload) |
| `change_ip_repeatedly(i, n)` | `tornet rotate --interval i --count n` |
| `tornet --ip` | `tornet ip` |
| `tornet --interval i --count n` | `tornet start`, then `tornet rotate` |
| `tornet --stop` | stops rotation loops only; `tornet stop` stops TorNet's Tor |
| `tornet --auto-fix` | only prints the install commands for your system |

## Threat model

TorNet 3.0 is designed to protect people on Linux who want specific programs
to use Tor, including people in censored networks who may be at risk if the
tool fails. In short:

- **Against whom:** a local network observer, ISP or censor; the sites you
  visit; other users on the same machine or network; and anyone who later
  reads your files or logs.
- **What it is designed to do:** fail closed, resolve DNS through Tor, keep
  the proxy and control access local and authenticated, keep secrets out of
  its output and files, never touch system Tor, and send no telemetry.
- **What it will not do:** protect programs that are not set up to use its
  SOCKS port, hide that you use Tor, guarantee a connection through
  censorship, protect a compromised machine, or make you anonymous.

Read the full [threat model](https://github.com/ayadseghairi/tornet/blob/v3.0.0rc1/docs/threat-model.md). To report a security
problem, see [SECURITY.md](https://github.com/ayadseghairi/tornet/blob/v3.0.0rc1/SECURITY.md); please do not open a public issue.
## 💚 Support TorNet

TorNet is an open-source project developed to make using the Tor network easier and more accessible.

If you find TorNet useful, consider supporting its development with a crypto donation. Your contribution helps maintain the project, improve existing features, and support future development.

### ₮ Donate with USDT

You can support TorNet using USDT on the following networks:

| Network | USDT Address |
|---|---|
| **TRC20 (TRON)** | `TYdwrQ7ynqwMQUNuXkMPzzmZLzFwS2US5E` |
| **BEP20 (BNB Smart Chain)** | `0x345208ff96ef23cb887f16b291047484e1283b4c` |

### ⚠️ Important

- Make sure you select the correct network before sending your donation.
- Only send **USDT** to the addresses listed above.
- Do not send TRC20 USDT through BEP20, or BEP20 USDT through TRC20.
- Sending funds through an unsupported network or asset may result in permanent loss.
- Always verify the address and network before confirming your transaction.

### 🙏 Thank You!

Every contribution, regardless of its size, is greatly appreciated.

Your support helps keep **TorNet open-source, maintained, and continuously improving.**

**Thank you for supporting independent open-source development!** ❤️

## License

MIT · Based on [ByteBreach/tornet](https://github.com/ByteBreach/tornet)
