# TorNet

This documentation covers **TorNet 2.2.2**, the stable release on
[PyPI](https://pypi.org/project/python-tornet/) (package name
`python-tornet`).

!!! note "TorNet 3.0.0rc1"
    3.0.0rc1 is a release candidate (a pre-release for testing) and works
    differently: it runs its own Tor instead of the system service. These
    pages do not cover it; see the
    [3.0.0rc1 README](https://github.com/ayadseghairi/tornet/blob/v3.0.0rc1/README.md).
    `pipx install python-tornet` installs 2.2.2; the release candidate
    needs `pipx install python-tornet==3.0.0rc1`.

TorNet is a Linux command-line tool and Python library. It asks the Tor
service on your machine to change its exit IP address on a schedule, and
shows the IP address that websites see when you connect through Tor.

!!! warning "Upgrade from 2.2.1 or earlier"
    TorNet 2.2.1 and earlier can reveal your real IP address, leak DNS
    lookups outside Tor, stop the system Tor service on Ctrl+C, and kill
    unrelated processes. Upgrade to 2.2.2:
    `pip install --upgrade python-tornet` (or `pipx upgrade python-tornet`).
    See the [changelog](changelog.md).

## What TorNet does and does not do

- **Only traffic you send to Tor's SOCKS port goes through Tor.** That port
  is `127.0.0.1:9050`. A program goes through Tor only if you configure it
  to use that port with remote DNS (`socks5h`). Everything else on your
  machine connects directly, as before.
- **TorNet does not make you anonymous.** Changing the exit IP does not by
  itself make you harder to identify. For browsing, use
  [Tor Browser](https://www.torproject.org/download/).
- **TorNet does not help you connect to Tor if Tor is blocked** where you
  are. It has no bridge support in 2.2.2.
- **TorNet uses the system Tor service.** Starting TorNet and every IP
  change run `sudo systemctl start tor` or `sudo systemctl reload tor`
  (`sudo service tor start` / `reload` on systems without systemd).
  See [known limits](limits.md).

## Requirements

- Linux with the `tor` package from your distribution, managed by systemd
  (`systemctl`) or SysV init (`service`).
- Python 3.7 or newer. Python 3.6 is not supported.
- `sudo` rights, for the `systemctl` commands above.

## Next steps

- [Installation](installation.md)
- [Usage](usage.md)
- [Known limits](limits.md)
- [Security](security.md)
