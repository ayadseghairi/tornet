# TorNet

> **Security update: if you use TorNet 2.2.1 or earlier, upgrade to 2.2.2
> now** (`pip install --upgrade python-tornet`). Earlier versions can
> reveal your real IP address (`tornet --ip` falls back to a direct
> connection), leak DNS lookups outside Tor, stop the system Tor service on
> Ctrl+C, and kill unrelated processes whose command line contains
> "tornet". Their Docker setup is an open proxy. Python 3.7 or newer is
> required to get 2.2.2.

Automates IP address rotation via the Tor network.  
Published on [PyPI](https://pypi.org/project/python-tornet/) · 252 ⭐

[![Made in Algeria](https://www.madeinalgeria.dev/badge/tornet.svg)](https://www.madeinalgeria.dev/projects/tornet)

## What TorNet does and does not do

- Only traffic from applications you configure to use the SOCKS port
  (`127.0.0.1:9050`, with remote DNS) goes through Tor. Everything else on
  your machine connects directly.
- TorNet does not make you anonymous. Changing the exit IP does not by
  itself increase anonymity. For browsing, use Tor Browser.
- TorNet does not guarantee that Tor can connect from a censored network.

## Threat model (TorNet 3.0, in development)

TorNet 3.0 is designed to protect people on Linux who want specific programs
to use Tor, including people in censored networks who may be at risk if the
tool fails. In short:

- **Against whom:** a local network observer, ISP or censor; the sites you
  visit; other users on the same machine or network; and anyone who later
  reads your files or logs.
- **What it is designed to do:** fail closed (never connects directly when Tor is not
  ready), resolve DNS through Tor, keep the proxy and control access local
  and authenticated, keep bridge lines and secrets out of logs, never
  touch system Tor, and send no telemetry.
- **What it will not do:** protect programs that are not set up to use its
  SOCKS port, hide that you use Tor, guarantee a connection through
  censorship, protect a compromised machine, or make you anonymous.

**Upstream proxy (planned for 3.0, not available yet).**
`tornet start --proxy socks5://127.0.0.1:1080` will send Tor's connections
through a SOCKS5 proxy. This MAY help when Tor is blocked on your network,
but it is not guaranteed to work. If the proxy is down or wrong, TorNet
reports that it could not connect and never connects without the proxy.

- SOCKS5 itself is not encrypted. A plain proxy on another machine does not
  hide from network inspection that you use Tor.
- Prefer a local encrypted tunnel, such as
  `ssh -D 127.0.0.1:1080 -N user@server`, and point `--proxy` at it.
- The proxy or SSH server operator sees your IP address and that you use Tor.
- Only IP addresses are accepted for the proxy, not hostnames. Tor would look
  a hostname up outside Tor.
- obfs4 bridges are not supported yet.

Read the full [threat model](docs/threat-model.md). To report a security
problem, see [SECURITY.md](SECURITY.md); please do not open a public issue.

## What 2.2.2 fixes

- `tornet --ip` and `ma_ip()` only check through Tor. If Tor is not
  reachable they fail and never fall back to a direct connection.
- DNS lookups go through Tor (`socks5h`), and proxy environment variables
  (`HTTPS_PROXY`, `NO_PROXY`, ...) cannot change the route.
- No clear-text connectivity check to google.com at start.
- Ctrl+C never stops the system Tor service. `--stop` only stops TorNet
  rotation loops started by you, and never kills processes by name.
- Docker: the SOCKS port is published on `127.0.0.1` only, and Tor accepts
  clients only from localhost and the compose subnet.

Full details: [CHANGELOG.md](https://github.com/ayadseghairi/tornet/blob/v2.2.2/CHANGELOG.md).

## Still not fixed in 2.2.2

- Starting TorNet and every "IP change" still run `sudo systemctl start` /
  `reload tor` on the **system** Tor service.
- An "IP change" is a Tor reload, not a new-identity request, and nothing
  checks the result: the exit IP may stay the same.
- Nothing checks that Tor has finished connecting (bootstrapping).
- `--auto-fix` installs packages without asking again, once you pass the
  flag.
- `--stop` only finds loops started by 2.2.2 or later, in the same PID
  namespace (for example, not loops running inside a container).
- Docker is unsupported: the container is a plain Tor proxy and does not
  rotate IPs. See [DOCKER.md](https://github.com/ayadseghairi/tornet/blob/v2.2.2/DOCKER.md).

These are planned for TorNet 3.0.

## Installation

Requires Linux and Python 3.7 or newer. **Python 3.6 is not supported.**
On Python 3.6, pip would install 2.2.1 or earlier, which have the security
problems listed at the top, so do not use TorNet there.

```bash
pip install python-tornet
```
```bash
yay -S python-tornet  # Arch Linux
```

## Usage
```bash
tornet --interval 60 --count 10   # Change IP every 60s, 10 times
tornet --interval 60 --count 0    # Change IP indefinitely
tornet --ip                        # Show the IP seen through Tor
tornet --stop                      # Stop TorNet loops (Tor keeps running)
tornet --auto-fix                  # Install missing dependencies
```

## Verify Your IP
```bash
curl --socks5-hostname 127.0.0.1:9050 https://check.torproject.org/api/ip
```

## Python API
```python
from tornet import ma_ip, change_ip, initialize_environment, change_ip_repeatedly

initialize_environment()
print("Current IP:", ma_ip())   # None if Tor is not reachable
print("New IP:", change_ip())
change_ip_repeatedly(60, 10)
```

## Browser Configuration (Firefox)

`Preferences` → `Network Settings` → `Manual proxy`  
SOCKS Host: `127.0.0.1` · Port: `9050` · Enable: `Proxy DNS when using SOCKS v5`

## License

MIT · Based on [ByteBreach/tornet](https://github.com/ByteBreach/tornet)
