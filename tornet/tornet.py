#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# tornet - Automate IP address changes using Tor
# Author: Fidal
# Copyright (c) 2024 Fidal. All rights reserved.

import os
import sys
import time
import argparse
import requests
import subprocess
import signal
import shutil
import random
import stat
import atexit

try:
    from ._version import __version__
except ImportError:  # run as a plain script: python tornet/tornet.py
    _ns = {}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_version.py")) as _f:
        exec(_f.read(), _ns)
    __version__ = _ns["__version__"]

TOOL_NAME = "tornet"
VERSION = __version__

green = "\033[92m"
red = "\033[91m"
white = "\033[97m"
reset = "\033[0m"
cyan = "\033[36m"

def print_banner():
    """Print tool banner"""
    banner = f"""
{green}
████████╗ ██████╗ ██████╗ ███╗   ██╗███████╗████████╗
╚══██╔══╝██╔═══██╗██╔══██╗████╗  ██║██╔════╝╚══██╔══╝
   ██║   ██║   ██║██████╔╝██╔██╗ ██║█████╗     ██║   
   ██║   ██║   ██║██╔══██╗██║╚██╗██║██╔══╝     ██║   
   ██║   ╚██████╔╝██║  ██║██║ ╚████║███████╗   ██║   
   ╚═╝    ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═══╝╚══════╝   ╚═╝   
{white}                    Version: {VERSION}
{white} +---------------------{cyan}({red}ByteBreach{cyan}){white}----------------------+{reset}
{white} +--------------{cyan}({red}Improved by Ayad Seghiri{cyan}){white}--------------------+{reset}
{reset}"""
    print(banner)

def log(msg: str):
    """Print info message"""
    print(f"{white} [{green}+{white}]{green} {msg}{reset}")

def error(msg: str, exit_code: int = 1):
    """Print error message and optionally exit"""
    print(f"{white} [{red}!{white}] {red}{msg}{reset}")
    if exit_code > 0:
        sys.exit(exit_code)

def warning(msg: str):
    """Print warning message"""
    print(f"{white} [{red}!{white}] {red}{msg}{reset}")

def is_root():
    """Check if running as root"""
    return os.geteuid() == 0

def has_sudo():
    """Check if sudo is available"""
    return shutil.which("sudo") is not None

def run_cmd(cmd, use_sudo=False, check=True):
    """Run command safely with optional sudo"""
    if use_sudo and not is_root():
        if not has_sudo():
            error("Root privileges required but sudo not available. Run as root or install sudo.", 2)
        cmd = ["sudo"] + cmd
    
    try:
        result = subprocess.run(cmd, check=check, capture_output=True, text=True)
        return result
    except subprocess.CalledProcessError as e:
        if check:
            error(f"Command failed: {' '.join(cmd)}\nError: {e.stderr.strip()}")
        return e

def detect_service_manager():
    """Detect if systemd or sysv init is used"""
    if shutil.which("systemctl") and os.path.exists("/run/systemd/system"):
        return "systemctl"
    elif shutil.which("service"):
        return "service"
    return None

def service_action(action):
    """Perform service action (start/stop/reload) on tor"""
    service_mgr = detect_service_manager()
    
    if service_mgr == "systemctl":
        cmd = ["systemctl", action, "tor"]
    elif service_mgr == "service":
        cmd = ["service", "tor", action]
    else:
        error("No supported service manager found (systemctl or service)", 3)
    
    result = run_cmd(cmd, use_sudo=True, check=False)
    if result.returncode != 0:
        warning(f"Failed to {action} tor service: {result.stderr.strip()}")
        return False
    return True

def detect_package_manager():
    """Detect available package manager"""
    managers = [
        ("apt", ["apt-get"]),
        ("dnf", ["dnf"]),
        ("yum", ["yum"]), 
        ("pacman", ["pacman"]),
        ("apk", ["apk"]),
        ("zypper", ["zypper"])
    ]
    
    for pm, binaries in managers:
        if any(shutil.which(binary) for binary in binaries):
            return pm
    return None

def install_package(package_name):
    """Install system package using detected package manager"""
    pm = detect_package_manager()
    if not pm:
        error("No supported package manager found. Please install packages manually.", 4)
    
    if pm == "apt":
        run_cmd(["apt-get", "update"], use_sudo=True)
        run_cmd(["apt-get", "install", "-y", package_name], use_sudo=True)
    elif pm == "dnf":
        run_cmd(["dnf", "install", "-y", package_name], use_sudo=True)
    elif pm == "yum":
        run_cmd(["yum", "install", "-y", package_name], use_sudo=True)
    elif pm == "pacman":
        run_cmd(["pacman", "-Sy", "--noconfirm", package_name], use_sudo=True)
    elif pm == "apk":
        run_cmd(["apk", "add", package_name], use_sudo=True)
    elif pm == "zypper":
        run_cmd(["zypper", "--non-interactive", "install", package_name], use_sudo=True)

def ensure_pip():
    """Ensure pip is available"""
    try:
        subprocess.run([sys.executable, "-c", "import pip"], check=True, capture_output=True)
        return True
    except subprocess.CalledProcessError:
        log("pip not found, attempting to install...")
        
        # Try ensurepip first
        try:
            run_cmd([sys.executable, "-m", "ensurepip", "--upgrade"])
            return True
        except:
            pass
        
        # Try system package manager
        try:
            pm = detect_package_manager()
            if pm == "apt":
                install_package("python3-pip")
            elif pm in ["dnf", "yum"]:
                install_package("python3-pip")
            elif pm == "pacman":
                install_package("python-pip")
            elif pm == "apk":
                install_package("py3-pip")
            elif pm == "zypper":
                install_package("python3-pip")
            return True
        except:
            error("Failed to install pip. Please install pip manually.", 5)

def ensure_requests():
    """Ensure requests package is available"""
    try:
        import requests
        return True
    except ImportError:
        log("requests package not found, installing...")
        ensure_pip()
        try:
            run_cmd([sys.executable, "-m", "pip", "install", "requests", "requests[socks]"])
            return True
        except:
            error("Failed to install requests package.", 6)

def is_tor_installed():
    """Check if tor binary is installed"""
    return shutil.which("tor") is not None

def ensure_tor():
    """Ensure tor is installed"""
    if is_tor_installed():
        return True
    
    log("tor not found, installing...")
    try:
        install_package("tor")
        return True
    except:
        error("Failed to install tor. Please install tor manually.", 7)

def is_tor_running():
    """Check if tor process is running"""
    if shutil.which("pgrep"):
        try:
            subprocess.run(["pgrep", "-x", "tor"], check=True, capture_output=True)
            return True
        except subprocess.CalledProcessError:
            return False
    
    # Fallback: check /proc
    try:
        for pid in os.listdir("/proc"):
            if pid.isdigit():
                try:
                    with open(f"/proc/{pid}/comm", "r") as f:
                        if f.read().strip() == "tor":
                            return True
                except:
                    continue
    except:
        pass
    
    return False

TOR_SOCKS_HOST = "127.0.0.1"
TOR_SOCKS_PORT = 9050
IP_CHECK_URL = "https://api.ipify.org"


def tor_proxies(host=TOR_SOCKS_HOST, port=TOR_SOCKS_PORT):
    """Proxy settings for requests.

    socks5h (not socks5) makes the proxy resolve hostnames, so DNS
    lookups go through Tor instead of the local resolver.
    """
    url = f"socks5h://{host}:{port}"
    return {"http": url, "https": url}


def tor_session():
    """A requests session that can only route through the Tor SOCKS port.

    trust_env=False stops HTTP(S)_PROXY, ALL_PROXY and NO_PROXY from the
    environment from replacing or bypassing the Tor proxy.
    """
    session = requests.Session()
    session.trust_env = False
    session.proxies = tor_proxies()
    return session


def get_ip_via_tor():
    """Get IP address via Tor proxy"""
    try:
        with tor_session() as session:
            response = session.get(IP_CHECK_URL, timeout=10)
        response.raise_for_status()
        return response.text.strip()
    except requests.RequestException:
        warning("Having trouble connecting to the Tor network. Please wait a moment.")
        return None

def get_current_ip():
    """Return the public IP address seen through Tor, or None.

    Fails closed: if Tor's SOCKS port cannot be used, this returns None.
    It never falls back to a direct connection, which would reveal the
    real IP address.
    """
    return get_ip_via_tor()


# Documented name used in the README and on the website since 2.x.
ma_ip = get_current_ip

def change_ip():
    """Change IP by reloading Tor service"""
    service_action("reload")
    time.sleep(2)  # Wait for new circuit
    return get_current_ip()

def print_ip(ip):
    """Print current IP address"""
    log(f"Your IP address is: {white}{ip}")

def change_ip_repeatedly(interval_str, count):
    """Change IP repeatedly with specified interval and count"""
    if count == 0:  # Infinite loop
        while True:
            try:
                sleep_time = parse_interval(interval_str)
                time.sleep(sleep_time)
                new_ip = change_ip()
                if new_ip:
                    print_ip(new_ip)
            except KeyboardInterrupt:
                break
    else:
        for _ in range(count):
            try:
                sleep_time = parse_interval(interval_str)
                time.sleep(sleep_time)
                new_ip = change_ip()
                if new_ip:
                    print_ip(new_ip)
            except KeyboardInterrupt:
                break

def parse_interval(interval_str):
    """Parse interval string (single number or range)"""
    try:
        if "-" in str(interval_str):
            start, end = map(int, str(interval_str).split("-", 1))
            return random.randint(start, end)
        else:
            return int(interval_str)
    except ValueError:
        error("Invalid interval format. Use number or range (e.g., '60' or '30-120')", 8)

def auto_fix():
    """Automatically fix dependencies"""
    log("Running auto-fix...")
    ensure_pip()
    ensure_requests()
    ensure_tor()
    log("Auto-fix complete")

# --- Tracking our own rotation loops -------------------------------------
#
# `tornet --stop` must only stop TorNet rotation loops started by this
# user. Each loop writes a PID file holding its PID and its process start
# time (from /proc). `--stop` signals a PID only if the process still has
# the same start time, belongs to the same user and is running tornet, so
# a reused PID is never signalled. Tor itself is never stopped.

PIDFILE_PREFIX = "loop-"
PIDFILE_SUFFIX = ".pid"
_own_pidfile = None


def runtime_dir():
    """Private (0700) per-user directory for PID files."""
    base = os.environ.get("XDG_RUNTIME_DIR")
    if base and os.path.isdir(base) and os.stat(base).st_uid == os.getuid():
        path = os.path.join(base, TOOL_NAME)
    else:
        path = os.path.join(os.path.expanduser("~"), ".local", "state", TOOL_NAME)
    os.makedirs(path, mode=0o700, exist_ok=True)
    st = os.lstat(path)
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
        raise OSError(f"{path} is not a directory owned by the current user")
    if stat.S_IMODE(st.st_mode) != 0o700:
        os.chmod(path, 0o700)
    return path


def proc_start_time(pid):
    """Start time of a process in clock ticks since boot, or None if gone."""
    try:
        with open(f"/proc/{pid}/stat", "r") as f:
            data = f.read()
    except OSError:
        return None
    # Field 2 (comm) may contain spaces; fields after it start past ')'.
    fields = data[data.rindex(")") + 2:].split()
    return int(fields[19])  # field 22: starttime


def proc_is_tornet(pid):
    """True if /proc/<pid>/cmdline looks like a tornet CLI process."""
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            argv = [a.decode(errors="replace") for a in f.read().split(b"\0") if a]
    except OSError:
        return False
    if any(os.path.basename(a) == TOOL_NAME for a in argv[:2]):
        return True
    for i, arg in enumerate(argv[:-1]):
        if arg == "-m" and argv[i + 1] in (TOOL_NAME, f"{TOOL_NAME}.tornet"):
            return True
    return False


def proc_uid(pid):
    try:
        return os.stat(f"/proc/{pid}").st_uid
    except OSError:
        return None


def write_pidfile():
    """Record this process as a running rotation loop. Best effort."""
    global _own_pidfile
    try:
        directory = runtime_dir()
        pid = os.getpid()
        path = os.path.join(directory, f"{PIDFILE_PREFIX}{pid}{PIDFILE_SUFFIX}")
        tmp = path + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(f"{pid} {proc_start_time(pid)}\n")
        os.replace(tmp, path)
        _own_pidfile = path
        atexit.register(remove_pidfile)
    except OSError as e:
        warning(f"Could not write PID file ({e}); 'tornet --stop' will not find this process.")


def remove_pidfile():
    global _own_pidfile
    if _own_pidfile:
        try:
            os.unlink(_own_pidfile)
        except OSError:
            pass
        _own_pidfile = None


def _unlink_if_present(path):
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass


def stop_services():
    """Stop TorNet rotation loops started by this user.

    Since 2.2.2 this never stops the Tor service and never kills processes
    by name.
    """
    try:
        directory = runtime_dir()
    except OSError as e:
        error(f"Cannot open TorNet runtime directory: {e}", 13)
    stopped = 0
    for name in sorted(os.listdir(directory)):
        if not (name.startswith(PIDFILE_PREFIX) and name.endswith(PIDFILE_SUFFIX)):
            continue
        path = os.path.join(directory, name)
        # A loop removes its own PID file when it exits, so the file can
        # disappear at any point below: treat that as "already stopped".
        try:
            if not stat.S_ISREG(os.lstat(path).st_mode):
                continue
            with open(path, "r") as f:
                pid_text, start_text = f.read().split()
            pid, start = int(pid_text), int(start_text)
        except FileNotFoundError:
            continue
        except (OSError, ValueError):
            warning(f"Removing unreadable PID file {name}.")
            _unlink_if_present(path)
            continue
        if pid == os.getpid():
            continue
        if (proc_start_time(pid) == start and proc_uid(pid) == os.getuid()
                and proc_is_tornet(pid)):
            try:
                os.kill(pid, signal.SIGTERM)
                stopped += 1
                continue
            except ProcessLookupError:
                pass
        # Gone, or the PID now belongs to a different process: never signal it.
        log(f"Removing stale PID file for process {pid} (not signalled).")
        _unlink_if_present(path)
    log(f"Stopped {stopped} {TOOL_NAME} rotation loop(s).")
    log("Tor itself was not stopped. To stop the system Tor service, run: "
        "sudo systemctl stop tor")


def signal_handler(sig, frame):
    """Exit cleanly on Ctrl+C / SIGTERM. Never stops Tor or other processes."""
    remove_pidfile()
    if sig == signal.SIGINT:
        print(f"\n{white} [{red}!{white}] {red}Program terminated by user.{reset}")
    sys.exit(128 + sig)

def initialize_environment():
    """Start the system Tor service. Returns True if the start command succeeded."""
    started = service_action("start")
    if started:
        log("Tor service started. Please wait for Tor to establish connection.")
    else:
        warning("Could not start the Tor service. TorNet will only work if Tor "
                f"is already listening on {TOR_SOCKS_HOST}:{TOR_SOCKS_PORT}.")
    log(f"Only applications you configure to use the SOCKS proxy "
        f"{TOR_SOCKS_HOST}:{TOR_SOCKS_PORT} (with remote DNS) go through Tor.")
    return started

def main():
    """Main function"""
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGQUIT, signal_handler)

    parser = argparse.ArgumentParser(description="TorNet - Automate IP address changes using Tor")
    parser.add_argument('--interval', type=str, default='60', help='Time in seconds between IP changes (or range like "30-120")')
    parser.add_argument('--count', type=int, default=10, help='Number of times to change IP. If 0, change IP indefinitely')
    parser.add_argument('--ip', action='store_true', help='Display current IP address and exit')
    parser.add_argument('--auto-fix', action='store_true', help='Automatically install missing dependencies')
    parser.add_argument('--stop', action='store_true', help='Stop TorNet rotation loops started by this user (does not stop Tor)')
    parser.add_argument('--version', action='version', version=f'%(prog)s {VERSION}')
    
    args = parser.parse_args()

    if args.stop:
        stop_services()
        return

    if args.ip:
        ip = get_current_ip()
        if not ip:
            error(f"Could not get an IP address through Tor at "
                  f"{TOR_SOCKS_HOST}:{TOR_SOCKS_PORT}. Is Tor running and "
                  f"bootstrapped? Not falling back to a direct connection.", 12)
        print_ip(ip)
        return

    if args.auto_fix:
        auto_fix()
        return

    # Check dependencies
    if not is_tor_installed():
        error("Tor is not installed. Run with --auto-fix to install automatically.", 10)

    try:
        import requests
    except ImportError:
        error("requests package not found. Run with --auto-fix to install automatically.", 11)

    print_banner()
    write_pidfile()
    initialize_environment()
    
    # Wait for tor to establish connection
    time.sleep(5)
    
    change_ip_repeatedly(args.interval, args.count)

if __name__ == "__main__":
    main()
