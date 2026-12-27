# Known limits

These limits apply to TorNet 2.2.2.

## How TorNet works with Tor

- **It uses the system Tor service.** Starting TorNet runs
  `sudo systemctl start tor`, and every IP change runs
  `sudo systemctl reload tor`. Other programs that use the same Tor service
  are affected by these reloads.
- **An "IP change" is a reload, not a new identity.** TorNet does not send
  Tor's new-identity request and does not check the result, so the exit IP
  may stay the same between cycles.
- **No bootstrap check.** TorNet does not check that Tor has finished
  connecting before it reports an IP. If Tor is not ready, the IP check
  fails.
- **`--auto-fix` installs packages without asking again** once you pass
  the flag.

## What goes through Tor

- Only programs configured to use the SOCKS port `127.0.0.1:9050` (with
  remote DNS) go through Tor. Everything else connects directly.
- TorNet does not make you anonymous, and changing the exit IP does not by
  itself make you harder to identify.
- TorNet has no bridge or pluggable transport support. It does not help if
  Tor is blocked on your network.

## Stopping loops

- `--stop` only finds loops started by TorNet 2.2.2 or later, by the same
  user, in the same PID namespace. A loop running inside a container or
  sandbox, stopped from outside, is not signalled; stop it with Ctrl+C or
  `kill`.
- Loops started by 2.2.1 or earlier cannot be found by `--stop`.

## Platforms

- Linux only. Python 3.7 or newer.
- The container files in the repository (Dockerfile, docker-compose.yml)
  are **unsupported** in 2.2.2: the container runs a plain Tor SOCKS proxy
  and does not change IPs.
