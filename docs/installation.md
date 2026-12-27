# Installation

TorNet needs Linux, Python 3.7 or newer, and the Tor service from your
distribution. TorNet 2.2.2 is published on PyPI as `python-tornet`.

!!! note "How these steps were checked"
    The pipx and virtual environment steps were run on Fedora with
    Python 3.15 on 2026-12-27, and installed `tornet 2.2.2` from PyPI.
    The AUR and distribution package commands were **not verified**.

## 1. Install Tor

Install the `tor` package with your distribution's package manager, for
example:

```bash
sudo apt install tor        # Debian, Ubuntu (not verified)
sudo dnf install tor        # Fedora (not verified)
sudo pacman -S tor          # Arch Linux (not verified)
```

TorNet starts and reloads this service with `sudo systemctl`.

## 2. Install TorNet

### With pipx (recommended)

[pipx](https://pipx.pypa.io/) installs TorNet in its own environment and
puts the `tornet` command on your `PATH`.

```bash
pipx install python-tornet
tornet --version            # tornet 2.2.2
```

To upgrade later: `pipx upgrade python-tornet`.

### In a virtual environment

```bash
python3 -m venv ~/.venvs/tornet
~/.venvs/tornet/bin/pip install python-tornet
~/.venvs/tornet/bin/tornet --version     # tornet 2.2.2
```

Use this if you also want the Python API in your own scripts: run them with
`~/.venvs/tornet/bin/python`.

### Arch Linux (AUR)

The AUR package `python-tornet` was at version 2.2.2-1 on 2026-12-27.
Install it with your AUR helper, for example:

```bash
yay -S python-tornet        # not verified
```

Check that `tornet --version` prints `tornet 2.2.2`. Do not use an older
version (see the [changelog](changelog.md)).

## Python 3.6

TorNet 2.2.2 needs Python 3.7 or newer. On Python 3.6, pip installs 2.2.1
or earlier instead, which have the security problems fixed in 2.2.2.
Do not use TorNet on Python 3.6.

## Uninstall

```bash
pipx uninstall python-tornet           # if installed with pipx
rm -r ~/.venvs/tornet                  # if installed in a virtual environment
```

The uninstall commands were **not verified**. Uninstalling TorNet does not
remove or stop the Tor service.
