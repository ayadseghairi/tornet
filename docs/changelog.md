# Changelog

The full changelog, including how 2.2.2 was tested, is in
[CHANGELOG.md on GitHub](https://github.com/ayadseghairi/tornet/blob/v2.2.2/CHANGELOG.md).

## 2.2.2 (2026-12-27): security hotfix

If you use 2.2.1 or earlier, upgrade: `pip install --upgrade python-tornet`
or `pipx upgrade python-tornet` (Python 3.7 or newer).

### Security fixes

1. **`--ip` could reveal your real IP address.** When no Tor process was
   found, `tornet --ip` fetched the address directly, without Tor. It now
   only goes through Tor; if Tor cannot be used it prints no address and
   exits with code 12, and `get_current_ip()` returns `None`.
2. **DNS leak.** Requests used `socks5://`, so host names were resolved
   outside Tor. They now use `socks5h://`.
3. **Proxy environment variables could redirect traffic.** `HTTPS_PROXY`
   and similar variables could replace the Tor proxy. They are now ignored.
4. **Clear-text request to google.com on every start.** Removed.
5. **Ctrl+C and `--stop` stopped system Tor and killed unrelated
   processes** (`systemctl stop tor` and `pkill -f tornet`). Ctrl+C now
   only exits.
6. **The Docker image was an open SOCKS proxy.** The port is now published
   on `127.0.0.1` only, and Tor accepts only localhost and the compose
   subnet.

### Behaviour changes

- `--stop` no longer stops system Tor. It only stops TorNet rotation loops
  started by the same user with 2.2.2 or later. To stop Tor, run
  `sudo systemctl stop tor` yourself.
- Ctrl+C no longer stops Tor, and exits with code 130.
- `tornet --ip` exits with code 12 when Tor cannot be reached.
- Python 3.7 or newer is required.
- The container setup is unsupported: it runs a plain Tor SOCKS proxy and
  does not change IPs.

### Other changes

- `from tornet import ma_ip` works again (the same function as
  `get_current_ip()`).
- If the Tor service fails to start, TorNet now says so.
- Removed an unused helper module that installed packages with `sudo` when
  run directly.

## Earlier versions

Versions 2.2.1 and earlier are not supported. See the
[GitHub releases](https://github.com/ayadseghairi/tornet/releases).
