# TorNet 3.0 threat model

Status: design document for TorNet 3.0 (in development). It describes what
3.0 is meant to do. It is not a description of 2.2.2; for that, see the
README and CHANGELOG of the 2.2.2 release.

TorNet is a command-line tool and Python library that helps people on Linux
reach the Tor network, including on headless machines and in censored
networks. It starts and supervises its own Tor process ("managed mode") or
uses an already-running system Tor ("system mode"). Applications that are
configured to use TorNet's SOCKS port then have their traffic carried by Tor.

**User safety comes before features.** Where a feature would weaken one of
the goals below, the feature loses.

## 1. Who TorNet protects

| ID | User | What they need |
|----|------|----------------|
| U1 | A person in a **censored network** who needs to reach Tor, possibly through obfs4 bridges. | To connect without exposing themselves more than necessary. They may face serious consequences if their Tor use or their bridges are discovered. See section 5. |
| U2 | A person on a **headless Linux machine** (server, Raspberry Pi, VPS) who wants specific programs to use Tor. | A way to start, check and stop Tor without a desktop and without running TorNet as root. |
| U3 | A **developer or researcher** who uses the Python library to send their own requests through Tor. | An API that fails loudly instead of silently connecting directly. |
| U4 | **Other users and services on the same machine**, including anyone who already relies on system Tor. | TorNet must not stop, reconfigure or take over their Tor, and must not open control or proxy ports they did not ask for. |

## 2. Assets

| ID | Asset | Why it matters |
|----|-------|----------------|
| A1 | The user's real IP address | It identifies the user to destinations, and to anyone those destinations share data with. |
| A2 | Which destinations the user contacts, including DNS lookups | It reveals what the user does. |
| A3 | Bridge lines | They let a censor block those bridges and can show that the user tried to evade censorship. |
| A4 | Tor control access (control socket or port, auth cookie) | Whoever controls Tor can read its state, change its configuration, and point it elsewhere. |
| A5 | Local files (configuration, state, logs) | Anyone who reads them later may learn A1–A3. |
| A6 | The user's system (packages, system Tor, other processes) | TorNet must not break it or make changes the user did not approve. |
| A7 | The upstream proxy address and password, if the user sets them | Like a bridge, a private proxy or SSH server the user relies on can be blocked once it is known, and it can point to the user. |

## 3. Adversaries (from whom)

| ID | Adversary | Capabilities assumed | Goals |
|----|-----------|----------------------|-------|
| T1 | **Local network observer, ISP or national censor** | Sees, and can block, delay or tamper with, all traffic between the machine and the internet. Can block known Tor relays and directory authorities. May inspect traffic to recognise Tor or pluggable transports, and may probe suspected bridges. | Learn A2. Detect Tor use. Block access to Tor. Discover A3. |
| T2 | **Destination services** (websites, APIs) | See traffic arriving from a Tor exit. Can fingerprint the client and correlate accounts and behaviour. | Learn A1. Link sessions to one person. |
| T3 | **Other unprivileged local users or processes** | Can connect to loopback ports and read world-readable files. | Use the SOCKS proxy. Control Tor (A4). Read A3 and A5. |
| T4 | **Devices on the same LAN** | Can reach ports bound to non-loopback addresses. | Use an exposed SOCKS port as an open proxy. Control Tor. |
| T5 | **Someone who later gets the user's files** (device seizure, backup, a log pasted into a bug report) | Reads disk contents and logs after the fact. | Learn A1, A3, and that Tor was used. |
| T6 | **Package-ecosystem attackers** | Publish look-alike packages, as in issue #15, where a user installed an unrelated "python-signal" package to fix an error. | Get code running on the user's machine. |
| T7 | **The operator of an upstream proxy** (only when `--proxy` is used) | Sees the user's real IP address, the Tor relays they connect to (so it knows they use Tor), and the timing and volume of their traffic. Can block or delay it, or hand records to others. Cannot read the content: that is inside Tor's encryption. | Learn A1 and that the user uses Tor. Block access. |

## 4. Security goals (what TorNet 3.0 does)

| ID | Goal | How |
|----|------|-----|
| G1 | **Fail closed.** | TorNet never falls back to a direct connection. If Tor is not reachable, or has not reached bootstrap 100%, every TorNet operation that would send traffic fails with an error. `status` reports CONNECTED only at bootstrap phase 100 (see [tor-reference.md](tor-reference.md)). With `--proxy`, Tor is started with `Socks5Proxy` or `HTTPSProxy` from the first moment, so it never tries a direct connection. With bridges, Tor is started with `UseBridges 1` and only those bridges, so it never connects to public relays directly; a direct connection needs an explicit `--no-bridges`. If the proxy or the bridges do not work, TorNet's bootstrap timeout reports NOT CONNECTED and stops Tor. Combinations of transport and proxy that did not pass TorNet's tests are refused. |
| G2 | **DNS through Tor for TorNet's own requests.** | TorNet's own requests use `socks5h`, so Tor resolves hostnames. Proxy environment variables (`HTTPS_PROXY`, `NO_PROXY`, ...) are ignored. **Exception, by design of the transports:** without an upstream proxy, the meek_lite and Snowflake transports look up host names with the system resolver, outside Tor, before Tor is connected (measured in test E3, see section 4a). obfs4 makes no DNS lookups. With an upstream proxy, no transport that TorNet allows made a DNS lookup. |
| G3 | **Local-only control and proxy.** | SOCKS binds to `127.0.0.1` only. Control uses a Unix socket in a 0700 directory, or a loopback port. Authentication is SAFECOOKIE, never the deprecated COOKIE method and never no-auth. |
| G4 | **Secrets stay out of output.** | Bridge lines, cookies, passwords and the user's real IP are never written to logs, error messages or status output. Bridge lines, and an upstream proxy address that is not on loopback, are shown masked. The `HOST` and `HOSTADDR` fields of Tor bootstrap warnings are redacted, because they can contain a bridge address. |
| G5 | **Private files.** | Configuration and data directories are created 0700 and files 0600. TorNet refuses to use them if they are owned by another user or readable by others. |
| G6 | **Don't disturb the system.** | TorNet never stops, restarts or reconfigures system Tor. Managed mode uses its own DataDirectory and a non-default SOCKS port, never 9050. TorNet never installs packages, runs `pip`, uses `sudo`, or changes system files without explicit consent. It prints the commands for the user to run instead. |
| G7 | **No phoning home.** | No telemetry, analytics, update checks or automatic crash uploads. TorNet's own requests go only through Tor, and only when the user asks for one (for example an IP check). Tor itself, and the transport Lyrebird runs for it, connect directly to relays, bridges, or the transport's servers (section 4a), or only to the upstream proxy when one is set. |
| G8 | **Honest status.** | Errors say what failed and what the user can do. TorNet never claims anonymity or guaranteed circumvention, and never reports a new identity or exit IP that Tor did not provide. |

## 4a. What each transport sends outside Tor before Tor is connected

Measured on 2026-12-27 with Lyrebird 0.10.0 and the built-in bridges of
the Tor Expert Bundle 16.0.4, without an upstream proxy, in an isolated
network namespace with every packet captured (test E3, see
[tor-reference.md](tor-reference.md)). Everything listed here is sent
**directly**, not through Tor. A network observer (T1) sees it.

| Transport | DNS lookups (system resolver) | Direct connections |
|-----------|-------------------------------|--------------------|
| obfs4 | none | TCP to the bridge addresses only |
| meek_lite | the front domain named in the bridge line (in the test, one name) | TLS (TCP 443) to the CDN behind that name |
| Snowflake | the broker's front domains and the STUN servers named in the bridge line (in the test, 7 names) | TLS to the broker's CDN; UDP to STUN servers and to the WebRTC peers (Snowflake proxies, run by volunteers, who see the user's IP address) |
| WebTunnel | not measured | not measured (no bridge line was available for testing) |

A censor can therefore see that a meek_lite or Snowflake user contacted the
CDN, broker and STUN names in the bridge line, and can block those names or
addresses.

## 5. Users in censored networks (U1)

For U1, a failure of the tool can be more dangerous than having no tool. The
design therefore assumes U1 may be at risk if any of the following happens,
and states what TorNet does about each.

| Failure | Risk to the user | What TorNet 3.0 does |
|---------|------------------|----------------------|
| TorNet silently connects directly when Tor fails. | Destinations and the censor see the user's real traffic (A1, A2). | Never (G1). There is no direct fallback anywhere, including in the library API and the IP check. |
| TorNet tries a **direct** connection to Tor when the user meant to use bridges. | A connection to public Tor relays is visible to T1 and can itself reveal Tor use, even if it is blocked. | If bridges are configured, managed mode starts Tor only with `UseBridges 1` and those bridges. If Lyrebird is missing or a bridge line is invalid, `start` refuses to run and does not fall back to a direct connection. The documentation tells U1 to add bridges **before** the first `start`. |
| TorNet makes extra network requests of its own (connectivity checks, update checks, telemetry). | Each request outside Tor is visible to T1. 2.2.1 sent a clear-text request to google.com on every start. | None (G7). `diagnose` runs local checks only. Any check that touches the network goes through Tor and only runs when the user asks for it. |
| Bridge lines end up in logs, error messages, screenshots or bug reports. | T5 or a helper who receives the log learns the bridges, and the bridges get blocked or the user is identified. | Bridges are never printed in full (G4). Logs and errors redact them. The bug report template will ask for `diagnose` output, which contains no bridges. |
| The status says "connected" while Tor is still bootstrapping. | The user starts using an application and it fails, or a misconfigured application connects directly. | CONNECTED only at bootstrap 100 (G1). Otherwise `status` shows the progress and the last warning, redacted. |
| Seizure of the device (T5). | Configuration, bridge lines and Tor state on disk show that Tor and bridges were used. | **Not protected.** Files are private (0600) but **not encrypted**, and TorNet does not hide that it is installed. Users at this level of risk should use full-disk encryption, or a system designed for it, such as Tails. |
| The user sets an upstream proxy (`--proxy`), and the proxy is down, wrong or blocked. | If Tor went around the proxy, the censor would see a direct connection to Tor. | Tor is configured with `Socks5Proxy` before it starts, so it has no direct path. In test E1, with the proxy stopped, on a wrong port, or not a SOCKS server, Tor made no other connection. TorNet reports NOT CONNECTED with the reason it can see (refused, handshake failed, timeout). It accepts only an IP address for the proxy, because Tor resolves a proxy hostname with the system resolver, outside Tor (E1). See [tor-reference.md](tor-reference.md#upstream-socks5-proxy-observed-behaviour-e1). |
| The upstream proxy (SOCKS5 or HTTP CONNECT) is on another machine. | Neither SOCKS5 nor Tor's `HTTPSProxy` (plain HTTP CONNECT) is encrypted. Anyone on the path between the user and the proxy can read which Tor relays the user asks for, and still recognise Tor's traffic. The proxy operator (T7) sees the user's IP address and that they use Tor. | **Not protected.** An upstream proxy MAY help when Tor's relays are blocked but the proxy is not. It is not guaranteed to work and it does not hide Tor use. TorNet recommends a local encrypted tunnel instead, for example `ssh -D 127.0.0.1:1080 -N user@server`, with `--proxy socks5://127.0.0.1:1080`. The network then sees SSH traffic to that server, and the server's operator still sees the user's IP address and their Tor use. Proxy and transport combinations that were not tested to 100% are refused. |
| The user gives the proxy a user name and password. | SOCKS5 user name/password authentication (RFC 1929) and HTTP Basic authentication both send the password unencrypted to the proxy, so anyone on that path can read it. Tor's control interface returns it to anyone holding the control cookie (`GETCONF`). With a transport, Tor passes it to Lyrebird in the `TOR_PT_PROXY` environment variable, which the same user and root can read. | **Partly protected.** TorNet never takes the password on the command line, never writes it to its own files or logs, and gives it to Tor only on Tor's standard input. A proxy password should be treated as low-value: use a password only for this proxy, and prefer a local encrypted tunnel. |
| obfs4 is detected or bridges are blocked. | The user cannot connect, and probing may confirm Tor use. | **Not protected.** obfs4 makes Tor traffic harder to recognise. It does not make detection impossible, and it does not guarantee a connection. TorNet reports that it could not connect and never falls back. Each transport has a different trace on the network: meek_lite, WebTunnel and Snowflake look up and contact domain names (CDN fronts, the WebTunnel server, STUN servers and the Snowflake broker). What each one sent in TorNet's tests is listed in [tor-reference.md](tor-reference.md). |

## 6. What TorNet does not protect against

- **Traffic from applications that are not configured to use TorNet's SOCKS
  port.** TorNet is not a VPN or a transparent proxy. Everything else on the
  machine, including system services, package updates and other programs,
  connects directly as before.
- **Applications that leak through their own behaviour.** That includes
  resolving DNS locally (for example `socks5` instead of `socks5h`), WebRTC,
  browser fingerprinting, cookies, logging into accounts, and plugins or
  programs that ignore proxy settings. For browsing, use Tor Browser.
- **Global or large-scale adversaries** who can observe traffic entering and
  leaving the Tor network and correlate it.
- **Malicious or monitored exit relays** reading or changing unencrypted
  traffic. Use end-to-end encryption (HTTPS).
- **A compromised machine**: malware, a malicious root user, or a malicious
  administrator. Root can read every file and control every process.
- **Hiding that Tor is used.** A direct connection to Tor is easy to
  recognise. Bridges and obfs4 make it harder, not impossible.
- **Guaranteed access through censorship.** TorNet cannot promise that Tor
  will connect.
- **Anonymity by changing the exit IP.** A new identity (`SIGNAL NEWNYM`) only
  gives new circuits for new connections. Changing exits often does not make
  a user anonymous, and can make their behaviour more distinctive.
- **Legal protection.** Using Tor or bridges may be illegal or dangerous in
  some places. TorNet cannot assess that for the user.
- **Inspection of a plain upstream proxy connection.** `--proxy` with a
  remote SOCKS5 or HTTP CONNECT proxy does not hide Tor from network
  inspection, and proxy passwords cross the network unencrypted. The proxy
  operator sees the user's IP address and that they use Tor.
- **Someone who can read the user's files.** Tor's own cache in TorNet's
  data directory (`state`, `cached-descriptors`) keeps the addresses of the
  bridges it used, as Tor needs them; the files are `0600` in a `0700`
  directory. `tornet bridge clear` does not erase that cache. Tor's log no
  longer contains them: with bridges or a remote proxy, TorNet makes Tor log
  errors only, because Tor 0.4.9.18 wrote a bridge address into its notice
  log despite `SafeLogging 1`.
- **Platforms other than Linux** (Windows, macOS), which 3.0 does not support.

## 7. Assumptions

- The machine, the kernel and the root account are trustworthy.
- The `tor` and `lyrebird` binaries come from a trusted source, such as the
  distribution or the Tor Project, and are not modified.
- Each TorNet user runs TorNet under their own Linux account.
- If the user sets an upstream proxy, they trust its operator with their IP
  address and the fact that they use Tor.
- The user configures their applications to use TorNet's SOCKS port with
  remote DNS. TorNet will document how, but cannot enforce it.

## 8. Residual risks to revisit

- **Not verified:** how Tor rate-limits NEWNYM. The control spec only says Tor
  "MAY rate-limit" it, so `identity new` must report what Tor replied.
- **Not verified:** the full format of the obfs4 `cert` value. TorNet will
  check only the overall shape of a bridge line (see
  [tor-reference.md](tor-reference.md)).
- **Not verified:** upstream proxy behaviour beyond tests E1 and E2 (local
  SOCKS5 and HTTP CONNECT test proxies, with and without a password). That
  covers Tor versions other than 0.4.9.18, IPv6 proxies (refused), remote
  proxies, failure periods longer than the bootstrap timeout, and an SSH
  tunnel as the proxy.
- Stem, the control library, is described by its own site as "mostly
  unmaintained" (see [decisions/0001-control-library.md](decisions/0001-control-library.md)).
- Two CLI processes (`start` and then `status`/`stop`/`identity`) find each
  other through files in the user's state directory. Stale or forged state
  must never cause TorNet to signal or trust the wrong process. This is a
  Phase 3 design item.
