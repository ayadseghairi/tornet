"""The tornet command."""

import argparse
import signal
import sys

from . import __version__, managed
from .errors import EXIT_CODES, TorNetError
from .redact import redact

LEGACY_FLAGS = {"--ip", "--interval", "--count", "--stop", "--auto-fix"}


class UI:
    def __init__(self, quiet=False, secrets=()):
        self.quiet = quiet
        self.secrets = list(secrets)

    def say(self, text):
        if not self.quiet:
            print(redact(text, self.secrets), flush=True)

    def warn(self, text):
        print("tornet: warning: " + redact(text, self.secrets), file=sys.stderr, flush=True)

    def error(self, text):
        print("tornet: " + redact(text, self.secrets), file=sys.stderr, flush=True)


def _epilog():
    codes = "\n".join(f"  {k:>2}  {v}" for k, v in EXIT_CODES.items())
    return ("Only programs you configure to use TorNet's SOCKS port (with remote DNS, "
            "socks5h) go through Tor. TorNet does not make you anonymous.\n\nExit codes:\n" + codes)


def parser():
    p = argparse.ArgumentParser(
        prog="tornet", description="Start, check and stop Tor on Linux. Fails closed.",
        epilog=_epilog(), formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"tornet {__version__}")
    sub = p.add_subparsers(dest="command", metavar="COMMAND")

    s = sub.add_parser("start", help="start TorNet's own Tor and wait until it is connected")
    s.add_argument("--socks-port", type=int, help="SOCKS port on 127.0.0.1 (default 9350; never 9050)")
    s.add_argument("--timeout", type=int, help="seconds to wait for bootstrap 100%% (default 180)")
    s.add_argument("--tor", dest="tor_binary", help="path to the tor program")
    s.add_argument("--foreground", action="store_true", help="stay attached; stop Tor on Ctrl+C")
    s.add_argument("--system", action="store_true", help=argparse.SUPPRESS)
    s.add_argument("--proxy", metavar="URL",
                   help="upstream proxy: socks5://[USER@]IP:PORT or http://[USER@]IP:PORT "
                        "(HTTP CONNECT, unencrypted). May help when Tor is blocked; not guaranteed.")
    s.add_argument("--proxy-password-file", metavar="FILE",
                   help="file (mode 0600) holding the proxy password; otherwise you are prompted")
    s.add_argument("--no-bridges", action="store_true",
                   help="connect to Tor directly even though bridges are configured")
    s.add_argument("--container", action="store_true",
                   help="inside a Podman container only: listen on the container's own address, "
                        "accepting only that address (for a port published on the host's 127.0.0.1)")

    b = sub.add_parser("bridge", help="manage bridge lines (obfs4, snowflake, webtunnel, meek_lite)")
    bsub = b.add_subparsers(dest="bridge_command", metavar="ACTION")
    ba = bsub.add_parser("add", help="add bridge lines from standard input or --file (never from the command line)")
    ba.add_argument("--file", metavar="FILE", help="read bridge lines from this file")
    bsub.add_parser("list", help="show configured bridges, masked")
    br = bsub.add_parser("remove", help="remove bridge number N (see list)")
    br.add_argument("number", type=int)
    bsub.add_parser("clear", help="remove all bridges")

    sp = sub.add_parser("stop", help="stop TorNet's own Tor")
    sp.add_argument("--system", action="store_true", help=argparse.SUPPRESS)

    st = sub.add_parser("status", help="show whether TorNet's Tor (or the system Tor) is connected")
    st.add_argument("--quiet", "-q", action="store_true", help="no output; exit code only")
    _system_args(st)

    i = sub.add_parser("identity", help="new Tor identity")
    isub = i.add_subparsers(dest="identity_command", metavar="ACTION")
    _system_args(isub.add_parser("new", help="send NEWNYM: new connections use new circuits"))

    d = sub.add_parser("diagnose", help="local checks; safe to paste into a bug report")
    d.add_argument("--network", action="store_true",
                   help="also ask check.torproject.org through TorNet's Tor (never directly)")

    sub.add_parser("ip", help="ask check.torproject.org, through Tor, which exit IP it sees")

    r = sub.add_parser("rotate", help="request a new identity at an interval")
    r.add_argument("--interval", default="60", help="seconds, or a range such as 60-120")
    r.add_argument("--count", type=int, default=0, help="number of times (0 = until stopped)")
    return p


def _system_args(p):
    p.add_argument("--system", action="store_true",
                   help="use the already-running system Tor (read-only; never reconfigured)")
    p.add_argument("--control-socket", help="system Tor control socket (default /run/tor/control)")
    p.add_argument("--control-port", type=int, help="system Tor control port on 127.0.0.1")


def legacy_parser():
    p = argparse.ArgumentParser(prog="tornet")
    p.add_argument("--ip", action="store_true")
    p.add_argument("--interval", default="60")
    p.add_argument("--count", type=int, default=10)
    p.add_argument("--stop", action="store_true")
    p.add_argument("--auto-fix", action="store_true")
    return p


SYSTEM_REFUSED = ("TorNet never starts, stops or reconfigures the system Tor service. "
                  "Manage it with your system's tools (for example: sudo systemctl {} tor).")


def cmd_start(args, ui):
    if args.system:
        from .errors import Unsupported
        raise Unsupported(SYSTEM_REFUSED.format("start"))
    # SIGTERM (for example 'podman stop', where TorNet is PID 1 and an
    # unhandled SIGTERM is ignored) is treated like Ctrl+C during start, so
    # the Tor being started is shut down and its state removed.
    signal.signal(signal.SIGTERM, _sigterm_as_interrupt)
    from .api import build_options
    opts = build_options(args.socks_port, args.timeout, args.foreground, args.tor_binary,
                         proxy=args.proxy, proxy_password_file=args.proxy_password_file,
                         no_bridges=args.no_bridges)
    ui.secrets += opts.secrets
    if args.container:
        from . import container
        container.apply(opts)
        ui.say(f"Container mode: Tor listens on port {opts.socks_port} of the container's own address "
               "and accepts only that address. Publish the port on the host's 127.0.0.1 only.")
    if opts.transports:
        ui.say(f"Using bridges ({', '.join(opts.transports)}) with Lyrebird {opts.pt_version or ''}. "
               "Tor will not connect without them.".replace("  ", " "))
    if opts.proxy_summary:
        ui.say(f"Using {opts.proxy_summary}. The proxy operator can see your IP address and that "
               "you use Tor; the connection to the proxy is not encrypted.")
    state, proc = managed.start(opts, report=ui.say)
    if args.container:
        ui.say(f"CONNECTED. SOCKS port {state.socks_port} in the container; on the host use "
               "socks5h://127.0.0.1:<published port> (only programs set to use it, with remote "
               "DNS, go through Tor).")
    else:
        ui.say(f"CONNECTED. SOCKS proxy: socks5h://{state.socks_host}:{state.socks_port} "
               "(only programs set to use it, with remote DNS, go through Tor).")
    if args.foreground:
        return 0 if managed.run_foreground(state, proc, report=ui.say) in (0, None) else 1
    return 0


def _sigterm_as_interrupt(sig, frame):
    raise KeyboardInterrupt


def cmd_stop(args, ui):
    if args.system:
        from .errors import Unsupported
        raise Unsupported(SYSTEM_REFUSED.format("stop"))
    state = managed.stop(report=ui.say)
    ui.say(f"Stopped TorNet's Tor (PID {state.pid}).")
    return 0


def cmd_status(args, ui):
    if args.quiet:
        ui.quiet = True
    if args.system or args.control_socket or args.control_port:
        from . import system
        st = system.status(args.control_socket, args.control_port)
        bs = st.bootstrap
        socks = ", ".join(st.listeners) or "none"
        if st.connected:
            ui.say(f"System Tor {st.version} at {st.where}: CONNECTED (bootstrap 100%). SOCKS: {socks}")
            return 0
        ui.say(f"System Tor {st.version} at {st.where}: NOT CONNECTED, bootstrap {bs.progress}% ({bs.tag}): {bs.summary}")
        return 9
    st = managed.status()
    if st.note:
        ui.say(st.note)
    if not st.running:
        ui.say("NOT RUNNING: no TorNet instance. Start one with 'tornet start'.")
        return 7
    if st.connected:
        ui.say(f"CONNECTED (bootstrap 100%). SOCKS proxy: socks5h://{st.state.socks_host}:{st.state.socks_port}")
        if st.state.transports:
            ui.say("Bridges: " + ", ".join(st.state.transports))
        if st.state.proxy:
            ui.say("Upstream proxy: " + st.state.proxy)
        return 0
    if st.bootstrap is not None:
        bs = st.bootstrap
        ui.say(f"NOT CONNECTED: bootstrap {bs.progress}% ({bs.tag}): {bs.summary}")
        if bs.warning:
            ui.say(f"Last warning from Tor: {bs.warning} ({bs.reason})")
    return 9


def cmd_identity(args, ui):
    if args.identity_command != "new":
        ui.error("usage: tornet identity new")
        return 2
    if args.system or args.control_socket or args.control_port:
        from . import system
        where = system.new_identity(args.control_socket, args.control_port)
        ui.say(f"System Tor at {where} accepted NEWNYM: new connections will use new circuits. "
               "The exit IP may stay the same, and Tor may delay the request.")
        return 0
    managed.new_identity()
    ui.say("Tor accepted NEWNYM: new connections will use new circuits. "
           "The exit IP may stay the same, and Tor may delay the request.")
    return 0


def cmd_ip(args, ui):
    from .ipcheck import check_via_tor
    state, note = managed.current()
    if state is None:
        ui.error(note or "No TorNet instance is running. Start one with 'tornet start'.")
        return 7
    from .ipcheck import ATTEMPTS
    try:
        is_tor, ip = check_via_tor(
            state.socks_port, state.socks_host,
            on_retry=lambda n, total: ui.say(f"The request through Tor failed; trying again through Tor ({n} of {total})."))
    except Exception:
        ui.error(f"Could not reach check.torproject.org through Tor after {ATTEMPTS} attempts. "
                 "Not trying a direct connection.")
        return 12
    if is_tor:
        # A confirmed Tor exit address is the point of this command, and it is
        # not the user's address, so it is printed without redaction.
        print(f"Exit IP seen through Tor: {ip} (confirmed Tor exit)", flush=True)
        return 0
    ui.error("check.torproject.org did not report this request as coming from Tor.")
    return 12


def cmd_rotate(args, ui):
    from . import legacy
    try:
        legacy.parse_interval(args.interval)
    except ValueError:
        ui.error("--interval must be a number of seconds, or a range such as 60-120.")
        return 2
    state, note = managed.current()
    if state is None:
        ui.error(note or "No TorNet instance is running. Start one with 'tornet start'.")
        return 7
    legacy.write_loop_pidfile()
    legacy.rotate(args.interval, args.count, report=ui.say)
    return 0


def cmd_bridge(args, ui):
    from . import bridges
    action = args.bridge_command
    if action == "add":
        if args.file:
            text = open(args.file, encoding="utf-8", errors="replace").read()
        else:
            if sys.stdin.isatty():
                ui.say("Paste bridge lines, then press Ctrl+D:")
            text = sys.stdin.read()
        added, dup = bridges.add(text)
        ui.say(f"Added {added} bridge(s)" + (f"; {dup} already present" if dup else "") +
               f". Stored in {bridges.store_path()} (mode 0600).")
        return 0
    if action == "list":
        current = bridges.load()
        if not current:
            ui.say("No bridges configured. Tor connects directly unless you add some.")
        for n, br in enumerate(current, 1):
            ui.say(f"{n:>2}  {br.masked()}")
        return 0
    if action == "remove":
        bridges.remove(args.number)
        ui.say(f"Removed bridge {args.number}.")
        return 0
    if action == "clear":
        bridges.save([])
        ui.say("Removed all bridges.")
        return 0
    ui.say("Usage: tornet bridge {add,list,remove,clear}")
    return 2


def cmd_diagnose(args, ui):
    from . import diagnose
    checks = diagnose.run(network=args.network)
    ui.say(diagnose.render(checks))
    return 1 if any(c.level == diagnose.FAIL for c in checks) else 0


def run_legacy(argv, ui):
    from . import legacy
    args = legacy_parser().parse_args(argv)
    ui.warn("these 2.x options are deprecated; see 'tornet --help' for the 3.0 commands.")
    if args.auto_fix:
        for line in legacy.auto_fix_instructions():
            ui.say(line)
        return 0
    if args.stop:
        legacy.stop_loops(report=ui.say)
        return 0
    if args.ip:
        code = cmd_ip(args, ui)
        return 12 if code == 7 else code   # 2.x exit code for "no answer through Tor"
    # --interval/--count: start TorNet's Tor if needed, then rotate.
    try:
        legacy.parse_interval(args.interval)
    except ValueError:
        ui.error("--interval must be a number of seconds, or a range such as 60-120.")
        return 2
    from .api import start
    start(report=ui.say)
    legacy.write_loop_pidfile()
    legacy.rotate(args.interval, args.count, report=ui.say)
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    ui = UI()
    try:
        managed.require_linux()
        if argv and argv[0] in LEGACY_FLAGS or any(a.split("=")[0] in LEGACY_FLAGS for a in argv[:1]):
            return run_legacy(argv, ui)
        args = parser().parse_args(argv)
        handlers = {"start": cmd_start, "stop": cmd_stop, "status": cmd_status,
                    "identity": cmd_identity, "ip": cmd_ip, "rotate": cmd_rotate,
                    "diagnose": cmd_diagnose, "bridge": cmd_bridge}
        if args.command is None:
            parser().print_help()
            return 2
        return handlers[args.command](args, ui)
    except TorNetError as exc:
        ui.error(str(exc))
        return exc.exit_code
    except KeyboardInterrupt:
        ui.error("interrupted.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
