# Security

## What TorNet 2.2.2 is designed to do

- TorNet's own requests (`tornet --ip`, `ma_ip()`) go only through Tor,
  using `socks5h` so Tor also resolves the host name. If Tor cannot be
  reached, they fail. They never fall back to a direct connection.
- Proxy environment variables (`HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`,
  `NO_PROXY`) are ignored, so they cannot send TorNet's requests elsewhere.
- TorNet makes no connectivity check outside Tor and sends no telemetry.
  The exception is `--auto-fix`, which runs your package manager (and pip)
  with their normal, direct network access.
- Ctrl+C and `--stop` never stop the Tor service, and `--stop` never kills
  processes by name.

## What TorNet does not protect against

- Traffic from programs that are not configured to use Tor's SOCKS port.
- Identification through your browser, accounts, cookies or behaviour.
  Changing the exit IP does not make you anonymous.
- Someone who controls your machine or your user account.
- Network blocking of Tor: TorNet 2.2.2 has no bridges.

See [known limits](limits.md) for how TorNet uses `sudo` and the system Tor
service.

## Supported versions

| Version | Supported |
|---------|-----------|
| 2.2.2 | Yes |
| 2.2.1 and earlier | **No.** They can reveal your real IP address, leak DNS lookups, stop the system Tor service and kill unrelated processes. Upgrade. |

## Reporting a vulnerability

Please do not report security problems in public GitHub issues. Email the
maintainer privately: **seghiri.ayad@univ-khenchela.dz**.

Ordinary email is not end-to-end encrypted. Do not include real bridge
lines, your real IP address, or anything that identifies you or your
location; use placeholders instead.
