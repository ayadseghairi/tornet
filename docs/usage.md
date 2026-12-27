# Usage

All examples use TorNet 2.2.2. Each command is marked with how it was
checked.

## Show the IP address seen through Tor

```bash
tornet --ip
```

TorNet asks `api.ipify.org` for your address through Tor
(`socks5h://127.0.0.1:9050`) and prints it.

- With Tor running, it printed a Tor exit address and exited with code 0.
  *(Run on 2026-12-27 with Tor 0.4.9.18 listening on 127.0.0.1:9050.)*
- With nothing listening on port 9050, it printed an error, **no IP
  address**, and exited with code 12. It never falls back to a direct
  connection. *(Run on 2026-12-27.)*

## Change the exit IP on a schedule

```bash
tornet --interval 60 --count 10     # every 60 seconds, 10 times
tornet --interval 30-120 --count 0  # random interval between 30 and 120 seconds, forever
```

TorNet starts the system Tor service with `sudo systemctl start tor`, then
on each cycle runs `sudo systemctl reload tor` and prints the IP seen
through Tor (on systems without systemd it uses `service tor start` and
`service tor reload`). Press Ctrl+C to stop: TorNet exits with code 130 and leaves
Tor running.

*Checked by the maintainer with the system Tor service on 2026-12-27:
three cycles printed three different exit IPs, with no errors.* A reload
is not a request for a new identity, and TorNet does not check the result,
so the exit IP can stay the same between cycles.

## Stop rotation loops

```bash
tornet --stop
```

Stops TorNet rotation loops started by your user with TorNet 2.2.2. It
does **not** stop Tor. To stop the Tor service, run
`sudo systemctl stop tor` yourself.

*Run on 2026-12-27 with no loop running: it reported "Stopped 0 tornet
rotation loop(s)" and exited with code 0.*

## Install missing dependencies

```bash
tornet --auto-fix
```

**Not verified.** This installs packages with `sudo` and your package
manager without asking again. Prefer installing Tor yourself (see
[Installation](installation.md)).

## Check Tor yourself

```bash
curl --socks5-hostname 127.0.0.1:9050 https://check.torproject.org/api/ip
```

`--socks5-hostname` makes Tor resolve the name, so the DNS lookup does not
leave your machine outside Tor. The reply contains `"IsTor":true` when the
request went through Tor. *(Run on 2026-12-27.)*

## Use Tor in other programs

Only programs you configure to use the SOCKS port go through Tor. Set the
proxy to SOCKS5, host `127.0.0.1`, port `9050`, and enable remote DNS
(for example `socks5h://127.0.0.1:9050`, or "Proxy DNS when using SOCKS
v5" in Firefox). The Firefox setting was **not verified**. For browsing,
Tor Browser is safer than a normal browser set to use a proxy.

## Python API

```python
from tornet import ma_ip

print("Current IP:", ma_ip())   # None if Tor cannot be reached
```

`ma_ip()` (the same function as `get_current_ip()`) returned a Tor exit
address with Tor running. *(Run on 2026-12-27.)*

The other functions use the system Tor service through `sudo` and were
**not verified** in these docs:

| Function | What it does |
|----------|--------------|
| `initialize_environment()` | Runs `sudo systemctl start tor`; returns whether that command succeeded. |
| `change_ip()` | Runs `sudo systemctl reload tor`, waits 2 seconds, then returns `ma_ip()`. |
| `change_ip_repeatedly(interval, count)` | Repeats `change_ip()`; `interval` may be a number of seconds or a range such as `"30-120"`, and `count=0` means forever. |

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 12 | `--ip`: no address could be obtained through Tor |
| 130 | Stopped with Ctrl+C |
