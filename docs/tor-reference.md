# Tor reference for TorNet 3.0

Every torrc option, control command, control event and pluggable-transport
setting that the TorNet 3.0 plan relies on, what the official documentation
says about it, and where that was read. Source IDs (S1, S3, ...) refer to
[sources.md](sources.md), which lists the exact URL and copy that was opened.

Rules for this document:

- An entry is **verified** only if the quoted behaviour was read in an opened
  source. Anything else is marked **not verified**.
- The Tor manual (S1) is the source for tag `tor-0.4.9.18`, the version TorNet
  is developed against. "S1 line N" is the line of the option's `[[Anchor]]`
  in that file. Behaviour may differ in other Tor versions (**not verified**).
- Control spec links point at section anchors that exist in the opened pages.

## Command line TorNet uses to start tor

`tor --defaults-torrc <empty file> -f - --DataDirectory <dir>`, with the
configuration written to tor's standard input.

| Option | Why | What the source says | Source |
|--------|-----|----------------------|--------|
| `-f -` | The configuration, including any proxy password, never touches the disk, and tor never reads `/etc/tor/torrc`. | "Specify a new configuration file to contain further Tor configuration options, or pass *-* to make Tor read its configuration from standard input." | S1 line 70 |
| `--defaults-torrc FILE` | Points at an empty file, so a distribution's `torrc-defaults` cannot add options. | "Specify a file in which to find default values for Tor options." Default `@CONFDIR@/torrc-defaults`. | S1 line 80 |
| `--DataDirectory DIR` | Repeats the DataDirectory on the command line, so other TorNet processes can recognise this exact process in `/proc`. | "an option on the command line overrides an option found in the configuration file". | S1, "THE CONFIGURATION FILE FORMAT" |

Observed in the Step 0 review on Fedora: without `-f`, tor read the system
`/etc/tor/torrc`, which asked for a control socket in `/run/tor`, and failed
to start.

## torrc options

### Options TorNet 3.0 will set in managed mode

| Option | Planned use | What the source says | Source |
|--------|-------------|----------------------|--------|
| `DataDirectory DIR` | A private directory per managed instance, so it never shares state with system Tor. | "Store working data in DIR. Can not be changed while tor is running." | S1 line 485 |
| `SocksPort [address:]port\|unix:path\|auto [flags]` | `127.0.0.1:<port>`, with a fixed, configurable port that is never 9050. | Opens a port "for connections from SOCKS-speaking applications". `auto` lets Tor pick a port. It can be given several times. Default 9050. The manual warns that binding a non-localhost address "could leak your information to anybody watching your network, and allow anybody to use your computer as an open proxy". | S1 line 1486 |
| `ControlSocket Path` | A Unix control socket inside the instance's 0700 data directory, so no TCP control port is opened. | "Like ControlPort, but listens on a Unix domain socket, rather than a TCP socket. '0' disables ControlSocket. (Unix and Unix-like systems only.) (Default: 0)" | S1 line 452 |
| `CookieAuthentication 0\|1` | Set to 1. TorNet authenticates with SAFECOOKIE (see below). | With 1, Tor allows control connections from a process that "knows the contents of a file named "control_auth_cookie", which Tor will create in its data directory". "This authentication method should only be used on systems with good filesystem security." Default 0. | S1 line 462 |
| `CookieAuthFile Path` | Only if the cookie must live outside the data directory. Not planned by default. | "overrides the default location and file name for Tor's cookie file." | S1 line 469 |
| `Log minSeverity[-maxSeverity] stderr\|stdout\|syslog` (and the `file` form) | `notice` to a file inside the data directory; **`err` when bridges or a proxy on another machine are used** (see SafeLogging). The file is deleted at every start. | Recognised levels: debug, info, notice, warn, err. "We advise using "notice" in most cases, since anything more verbose may provide sensitive information to an attacker who obtains the logs." | S1 line 695 |
| `SafeLogging 0\|1\|relay` | Not set (default 1). | "Tor can scrub potentially sensitive strings from log messages (e.g. addresses) by replacing them with the string [scrubbed]." "(Default: 1)". **Observed with Tor 0.4.9.18 at the default:** the notice log still contained `new bridge descriptor '…' (cached): … at <bridge address>`, and warn lines named the bridge address and port. So with bridges, or a proxy that is not on 127.0.0.1, TorNet sets the log level to `err`. Local test `test_bridge_logs.py`: with 3 obfs4 bridges, connected, and no bridge address in Tor's logs or in TorNet's output. | S1 line 909 |
| `SafeLogging 0\|1\|relay` | Leave at the default (1). Never set 0. | Scrubs "potentially sensitive strings from log messages (e.g. addresses)" by replacing them with `[scrubbed]`. "Tor may not heed this option when logging at log levels more verbose than Notice." Default 1. | S1 line 909 |
| `RunAsDaemon 0\|1` | 0. TorNet supervises the process itself. | "If 1, Tor forks and daemonizes to the background." "Can not be changed while tor is running." Default 0. | S1 line 903 |
| `PidFile FILE` | A PID file in the data directory, used with the control socket to find and verify a running instance. | "On startup, write our PID to FILE. On clean shutdown, remove FILE." | S1 line 872 |
| `UseBridges 0\|1` | 1 when the user has added bridges. | Tor will "fetch descriptors for each bridge listed in the "Bridge" config lines, and use these relays as both entry guards and directory guards." Default 0. | S1 line 1731 |
| `Bridge [transport] IP:ORPort [fingerprint]` | One line per obfs4 bridge the user added. | With UseBridges, Tor uses that relay as a bridge. If `transport` is given, "it must match a ClientTransportPlugin line". "Tor passes any "key=val" settings to the pluggable transport proxy as per-connection arguments". | S1 line 1076 |
| `ClientTransportPlugin transport exec path-to-binary [options]` | `ClientTransportPlugin obfs4 exec <path to lyrebird>`. | In this form Tor "launches the pluggable transport proxy executable in path-to-binary using options as its command-line options, and forwards its traffic to it." | S1 line 347 |
| `Socks5Proxy host[:port]` | Only with `tornet start --proxy socks5://IP:PORT`: `Socks5Proxy IP:PORT`. TorNet always writes an IP literal and an explicit port (see E1). | "Tor will make all OR connections through the SOCKS 5 proxy at host:port (or host:1080 if port is not specified)." | S1 line 999 |
| `Socks5ProxyUsername`, `Socks5ProxyPassword` | With `--proxy socks5://USER@IP:PORT`; the password comes from a 0600 file or a prompt, written quoted. | "If defined, authenticate to the SOCKS 5 server using username and password in accordance to RFC 1929. Both username and password must be between 1 and 255 characters." | S1 lines 1004, 1006 |
| `HTTPSProxy host[:port]` | With `--proxy http://IP:PORT`. | "Tor will make all its OR (SSL) connections through this host:port (or host:443 if port is not specified), via HTTP CONNECT rather than connecting directly to servers." | S1 line 669 |
| `HTTPSProxyAuthenticator username:password` | With `--proxy http://USER@IP:PORT`. | "If defined, Tor will use this username:password for Basic HTTPS proxy authentication, as in RFC 2617." | S1 line 676 |

### Options TorNet 3.0 will read but never set on system Tor

System mode never starts, stops or reconfigures system Tor. TorNet only
looks for a control socket or port it is allowed to use.

| Option | Why it matters | What the source says | Source |
|--------|----------------|----------------------|--------|
| `ControlPort [address:]port\|unix:path\|auto [flags]` | System Tor may expose control here. TorNet accepts only loopback or a Unix socket. | "unless you also specify one or more of HashedControlPassword or CookieAuthentication, setting this option will cause Tor to allow any process on the local host to control it." Default 0. Unix-socket flags: `GroupWritable`, `WorldWritable`, `RelaxDirModeCheck`. | S1 line 416 |
| `CookieAuthFileGroupReadable 0\|1` | On some systems the cookie is readable only by a group. TorNet will explain this instead of asking for sudo. | "If the option is set to 1, make the cookie file readable by the default GID." Default 0. | S1 line 473 |

### Options deliberately not used

| Option | Reason | Source |
|--------|--------|--------|
| `HashedControlPassword` | TorNet uses cookie authentication and never stores control passwords. | S1 line 650 |
| `ControlPortWriteToFile` | Not needed: managed mode uses a Unix control socket at a known path. | S1 line 447 |
| `ControlPort` with `WorldWritable`, or on a non-loopback address | It would let other users or hosts control Tor. | S1 line 416 |
| `DisableNetwork` | Not planned for 3.0. Note: "Tor will make still certain network-related calls (like DNS lookups) as a part of its configuration process, even if DisableNetwork is set", and "we don't listen for or accept any connections other than controller connections". | S1 line 558 |
| `SocksPolicy` | Only used inside the Podman container (see requirement RC3). The manual says "Any address not matched by some entry in the policy is accepted", so a policy must end with a reject-all rule. | S1 line 1480 |
| `Socks4Proxy`, `HTTPProxy` | Not supported: TorNet offers SOCKS5 and HTTP CONNECT (`HTTPSProxy`) only. `HTTPProxy` is "DEPRECATED: As of 0.3.1.0-alpha you should use HTTPSProxy." | S1 lines 995, 657 |
| `ClientOnly` | Not needed. The manual says "Tor is a client unless ORPort, ExtORPort, or DirPort are configured." | S1 line 1157 |
| `__OwningControllerProcess` | Not used for the default detached `start`. A later foreground mode may use it. It "will cause Tor to poll for the existence of a process with that PID, and exit if it does not find such a process". It is documented in the control spec, **not** in the manual (no `[[__OwningControllerProcess]]` entry in S1). | [S5, special config options](https://spec.torproject.org/control-spec/implementation-notes.html#special-config-options); [S3, TAKEOWNERSHIP](https://spec.torproject.org/control-spec/commands.html#takeownership) |

## Control protocol

### Authentication

| Item | Planned use | What the source says | Source |
|------|-------------|----------------------|--------|
| `PROTOCOLINFO` | First command on every connection: learn the auth methods and the cookie file path. | Reply lists `METHODS=` (`NULL`, `HASHEDPASSWORD`, `COOKIE`, `SAFECOOKIE`) and `COOKIEFILE=`. "All authentication cookies are 32 bytes long. Controllers MUST NOT use the contents of a non-32-byte-long file as an authentication cookie." | [S3 #protocolinfo](https://spec.torproject.org/control-spec/commands.html#protocolinfo) |
| `AUTHCHALLENGE SAFECOOKIE <ClientNonce>` | Start SAFECOOKIE. | Server returns `SERVERHASH` and `SERVERNONCE`. ServerHash = HMAC-SHA256("Tor safe cookie authentication server-to-controller hash", CookieString \| ClientNonce \| ServerNonce). The controller's AUTHENTICATE must send HMAC-SHA256("Tor safe cookie authentication controller-to-server hash", ...). May be used only once, before AUTHENTICATE. | [S3 #authchallenge](https://spec.torproject.org/control-spec/commands.html#authchallenge) |
| `AUTHENTICATE <hex>` | Finish SAFECOOKIE. | "250 OK on success or 515 Bad authentication"; "Tor closes the connection on an authentication failure". Before authenticating, only PROTOCOLINFO, AUTHCHALLENGE, AUTHENTICATE and QUIT are valid. | [S3 #authenticate](https://spec.torproject.org/control-spec/commands.html#authenticate) |
| Plain `COOKIE` method | **Never used.** | The COOKIE method "exposes the user running a controller to an unintended information disclosure attack", "is almost never safe to use", and "has been deprecated and will be removed from Tor". SAFECOOKIE is supported by all Tor versions after 0.2.3.12-alpha. | [S5 #authentication](https://spec.torproject.org/control-spec/implementation-notes.html#authentication) |

TorNet must verify `SERVERHASH` before sending AUTHENTICATE. This follows
from the HMAC definition in S3; the exact wording of a "MUST" requirement on
controllers was **not verified**.

### Commands and GETINFO keys

| Item | Planned use | What the source says | Source |
|------|-------------|----------------------|--------|
| `GETINFO status/bootstrap-phase` | `start` and `status`: report CONNECTED only at PROGRESS=100. | "Returns the most recent bootstrap phase status event sent", starting with "NOTICE BOOTSTRAP ..." or "WARN BOOTSTRAP ...". "Controllers should use this getinfo when they connect or attach to Tor to learn its current bootstrap state." | [S3 #getinfo](https://spec.torproject.org/control-spec/commands.html#getinfo) |
| `GETINFO net/listeners/socks` | Confirm which SOCKS address Tor really bound. | "A quoted, space-separated list of the locations where Tor is listening for connections of the specified type", e.g. `"127.0.0.1:9050"` or `"unix:/home/my_user/.tor/socket"`. | [S3 #getinfo](https://spec.torproject.org/control-spec/commands.html#getinfo) |
| `GETINFO process/pid` | Match the control connection to the PID in the state file. | "Process id belonging to the main tor process." | [S3 #getinfo](https://spec.torproject.org/control-spec/commands.html#getinfo) |
| `GETINFO version` | `diagnose`. | "The version of the server's software". | [S3 #getinfo](https://spec.torproject.org/control-spec/commands.html#getinfo) |
| `SETEVENTS STATUS_CLIENT` | Follow bootstrap progress live during `start`. | Events not listed are turned off. Reply 250 OK, or 552 for an unknown event code. | [S3 #setevents](https://spec.torproject.org/control-spec/commands.html#setevents) |
| `SIGNAL NEWNYM` | `identity new`. | "Switch to clean circuits, so new application requests don't share any circuits with old ones. Also clears the client-side DNS cache. (Tor MAY rate-limit its response to this signal.)" | [S3 #signal](https://spec.torproject.org/control-spec/commands.html#signal) |
| `SIGNAL SHUTDOWN` | `stop` (managed mode only). | "Controlled shutdown: if server is an OP, exit immediately. If it's an OR, close listeners and exit after ShutdownWaitLength seconds." Reply 250 OK, "or simply closes the socket if it was asked to close immediately". | [S3 #signal](https://spec.torproject.org/control-spec/commands.html#signal) |
| `QUIT` | Close control connections cleanly. | "Tells the server to hang up on this controller connection. This command can be used before authenticating." | [S3 #quit](https://spec.torproject.org/control-spec/commands.html#quit) |
| `TAKEOWNERSHIP` | Only with a future foreground mode. | "instructs Tor to shut down when this control connection is closed." | [S3 #takeownership](https://spec.torproject.org/control-spec/commands.html#takeownership) |

**Not verified:** how often Tor actually accepts NEWNYM. The control spec
only says Tor "MAY rate-limit" it and gives no interval. The often-quoted
"10 seconds" is not in any opened source. `identity new` must report what Tor
replied and must not promise a new exit IP.

### Events

| Item | Planned use | What the source says | Source |
|------|-------------|----------------------|--------|
| `650 STATUS_CLIENT ... BOOTSTRAP` | Live progress and failure reasons. | Arguments: `PROGRESS=num TAG=Keyword SUMMARY=String [WARNING=String] [REASON=Keyword] [COUNT=num] [RECOMMENDATION=Keyword] [HOST=QuotedString] [HOSTADDR=QuotedString]`. | [S4 #STATUS](https://spec.torproject.org/control-spec/replies.html#STATUS) |
| Bootstrap phase 100 | The only state TorNet reports as CONNECTED. | Phase 100 is `tag=done summary="Done"`: "A full 3-hop circuit has been established. Tor is ready to handle application connections now." | [S5 #bootstrap-phases](https://spec.torproject.org/control-spec/implementation-notes.html#bootstrap-phases) |

**Redaction requirement:** the `HOST` and `HOSTADDR` fields of a BOOTSTRAP
warning can name the relay or bridge Tor failed to reach. When bridges are in
use, that is the bridge address. TorNet must redact both fields before showing
or logging a bootstrap warning (see [threat-model.md](threat-model.md), G4).

## Upstream SOCKS5 proxy: observed behaviour (E1)

The manual (S1 line 999) says only that Tor makes "all OR connections"
through the proxy. It does not say whether any other connection (such as a
directory fetch or a DNS lookup) can bypass it, or what Tor does with a proxy
hostname. These points were therefore tested on Tor 0.4.9.18. They are
observations, not documented guarantees.

**Method.**
- Tor ran in an isolated network namespace (made with `pasta`) with a fresh
  DataDirectory each run and this torrc:
  `DataDirectory`, `SocksPort 127.0.0.1:9350`, `Socks5Proxy <value>`, `Log notice file`.
- The proxy ran outside the namespace: a minimal test SOCKS5 server (no
  authentication, CONNECT only). Inside the namespace, only loopback ports
  1080–1082 were forwarded to it.
- The systemd-resolved socket was hidden, so any DNS lookup had to appear as
  a packet.
- Two captures ran: every interface inside the namespace, and the
  namespace's external interface.
- A positive control first checked that a DNS lookup and a direct TCP
  connection from inside the namespace do appear in both captures.

**Results.** "Other traffic" means any packet that is not loopback traffic to
the proxy port or to Tor's own SOCKS port, ignoring the kernel's IPv6
interface setup messages (router solicitation, neighbour discovery, MLD) and
one ARP reply.

| Case | `Socks5Proxy` | Bootstrap | Other traffic inside | Other traffic outside |
|------|---------------|-----------|----------------------|-----------------------|
| Proxy up | `127.0.0.1:1080`, proxy running | 100% after 14 s. A request through Tor's SOCKS port then reported `"IsTor":true` | none | none |
| Proxy stopped | `127.0.0.1:1080`, proxy stopped | stuck at 4% for 90 s | none | none |
| Wrong port | `127.0.0.1:1081`, nothing listening | stuck at 4% for 90 s | none | none |
| Connection refused | `127.0.0.1:1084`, port not forwarded | stuck at 3% for 60 s, after 30 refused attempts | none | none |
| Not a SOCKS server | `127.0.0.1:1082`, server answers with HTTP | stuck at 4% for 90 s | none | none |
| Hostname | `proxy-test.invalid:1080` | Tor exited at startup | **4 DNS queries** for `proxy-test.invalid` | none (DNS went to the local resolver address) |

Notes:

- In the "not a SOCKS server" case, Tor logged 30 warnings that the server
  does not support any of its available authentication methods.
- Only the "connection refused" case produced a `Problem bootstrapping`
  warning. The "stopped", "wrong port" and "not a SOCKS server" cases
  produced none in 90 s. TorNet therefore cannot wait for Tor to report a
  proxy failure: its own bootstrap timeout (requirement R9.3) must report
  NOT CONNECTED.
- In the "stopped" and "wrong port" cases, the namespace's port forwarder
  accepted the connection and then closed it, so Tor logged "Connected to
  proxy" (4%). On a normal host the connection is refused, as in the
  "connection refused" case.
- In the "connection refused" case, Tor logged "The connection to the SOCKS5
  proxy server at 127.0.0.1:1084 just failed. Make sure that the proxy server
  is up and running." It also logged a `Problem bootstrapping` warning with
  `CONNECTREFUSED`.
- In the "hostname" case, Tor exited with "Socks5Proxy failed to parse or
  resolve. Please fix." Tor **resolves a proxy hostname with the system
  resolver, outside Tor and outside the proxy**. That is a DNS leak, so
  TorNet accepts IP literals only.
- In none of the failure cases did Tor fall back to a direct connection
  during the test period. Longer periods are **not verified**.
- The SOCKS5 CONNECT requests Tor sent to the proxy were readable in the
  capture. Wireshark decoded each relay's IP address and port. An observer
  between the user and the proxy can therefore see which Tor relays are
  being contacted (see the threat model).
- Tor's warnings name relays by IP address and fingerprint. With bridges they
  would name bridges. TorNet must not copy Tor's log lines into its own
  output unredacted.

**Not verified.**
- Using `Socks5Proxy` together with bridges or `ClientTransportPlugin`.
  TorNet 3.0.0 will refuse that combination until it has been tested.
- IPv6 proxy addresses.
- Proxies on other hosts.
- Tor versions other than 0.4.9.18.

## Upstream proxies with TorNet: test results (E2)

Run on 2026-12-27 with Tor 0.4.9.18, `tornet start --proxy ...`, and the
same isolated namespace and captures as E1. The proxies were local test
proxies (SOCKS5 with optional RFC 1929 authentication; HTTP CONNECT with
optional Basic authentication). The test password contained `#`, double
quotes, a backslash and spaces.

| Case | Result | Traffic other than to the proxy | DNS |
|------|--------|---------------------------------|-----|
| SOCKS5, no authentication | bootstrap 100%; `tornet ip`: confirmed Tor exit | none | none |
| SOCKS5, user name + password from a 0600 file | bootstrap 100%; the proxy received the password byte for byte | none | none |
| SOCKS5, wrong password | NOT CONNECTED after the timeout; Tor stopped | none | none |
| HTTP CONNECT, no authentication | bootstrap 100%; confirmed Tor exit | none | none |
| HTTP CONNECT, user name + password | bootstrap 100%; the proxy received the right `Proxy-Authorization` | none | none |
| HTTP CONNECT, wrong password | NOT CONNECTED after the timeout; Tor stopped | none | none |
| SOCKS5 proxy down | NOT CONNECTED after the timeout; Tor stopped | none | none |

In the runs that connected, the password was found nowhere: not in
TorNet's output, not in any file under TorNet's configuration, data and
runtime directories (Tor's data directory included), and not in Tor's
`/proc/PID/cmdline` or `/proc/PID/environ`.

The capture shows that **proxy credentials cross the network readable**:
- The HTTP proxy got `Proxy-Authorization: Basic <base64 of user:password>`
  in plain text.
- The SOCKS5 user name and password were readable in the sub-negotiation.

Not tested: proxies on another machine, and an SSH tunnel as the proxy.

### SOCKS5 has no encryption of its own

RFC 1928 (S22, section 4) says SOCKS requests are protected only "If the
negotiated method includes encapsulation for purposes of integrity checking
and/or confidentiality". Tor's proxy connection without authentication uses
the method `X'00' NO AUTHENTICATION REQUIRED`, and RFC 1928 defines no
encapsulation for it. E1 confirms this: the CONNECT requests were readable
plain text.

A local encrypted tunnel solves this: `ssh -D 127.0.0.1:1080 -N user@server`.
The `ssh(1)` manual (S23) says `-D` "Specifies a local "dynamic"
application-level port forwarding", in which "ssh will act as a SOCKS
server" and connections are "forwarded over the secure channel". `-N` means
"Do not execute a remote command". Binding to `127.0.0.1` keeps the SOCKS
port local. The SSH server's operator still sees the user's IP address and
the Tor relays they connect to. Running such a tunnel through TorNet is
**not verified** by E1 (E1 used a local test proxy, not SSH).

## Pluggable transports: obfs4 with Lyrebird

| Item | What the source says | Source |
|------|----------------------|--------|
| Client torrc line | `ClientTransportPlugin obfs4 exec /usr/local/bin/lyrebird` (README); `ClientTransportPlugin obfs4 exec /usr/bin/lyrebird` (man page example). | S12, S13 |
| Required bridge-line arguments | The obfs4 client reads `cert` (or, for old lines, both `node-id` and `public-key`) and `iat-mode`. It returns an error if `iat-mode` is missing or outside 0–2 (`iatNone`, `iatEnabled`, `iatParanoid`). | S14, `ParseArgs` and the constants block |
| Where arguments come from | Tor passes "key=val" settings on a `Bridge` line to the transport as per-connection arguments. | S1 line 1076 |
| Minimum Tor version | "Using the obfs4 protocol requires tor-0.2.5.x or later." | S13 |

So an obfs4 bridge line has the form
`obfs4 IP:ORPort FINGERPRINT cert=... iat-mode=N` (S1 line 1076 plus S14).

**Not verified:** the exact encoding and length of the `cert` value. S14
decodes it with `serverCertFromString`, whose definition was not read. TorNet
3.0 will check only the overall shape of a bridge line and leave full
validation to Lyrebird and Tor.

Lyrebird is a separate program. TorNet will look for it on `PATH` and in
common locations, and print installation instructions if it is missing. It
never installs it.

### Bridge options TorNet sets

| Option | When TorNet sets it | What the manual says | Source |
|--------|--------------------|----------------------|--------|
| `UseBridges 1` | Whenever bridges are configured and `--no-bridges` is not given. | "When set, Tor will fetch descriptors for each bridge listed in the "Bridge" config lines, and use these relays as both entry guards and directory guards." | S1 line 1731 |
| `Bridge transport IP:ORPort [fingerprint] key=val...` | One line per stored bridge, after TorNet checked its shape. | "If "transport" is provided, it must match a ClientTransportPlugin line. ... Tor passes any "key=val" settings to the pluggable transport proxy as per-connection arguments when connecting to the bridge." | S1 line 1076 |
| `ClientTransportPlugin transports exec path` | One line listing the transports the bridges use, with the Lyrebird path. | "the Tor client launches the pluggable transport proxy executable in path-to-binary ... and forwards its traffic to it." | S1 line 347 |

TorNet checks which transports the binary supports before starting Tor,
using the PT protocol (`TOR_PT_CLIENT_TRANSPORTS`, replies `CMETHOD` and
`CMETHODS DONE`; S24, S25). The probe starts the binary in an empty
temporary directory with a minimal environment and closes it right after.

## Transports with TorNet: test results (E3)

Lyrebird 0.10.0 from the Tor Expert Bundle 16.0.4 (S29), with its built-in
bridges (3 obfs4, 1 meek, 2 snowflake), Tor 0.4.9.18, on 2026-12-27. Each
run used `tornet start` in an isolated network namespace with every packet
captured inside it and on its external interface. DNS went through a
forwarded resolver address, so every lookup appears in the capture. A run
counts as passed only with bootstrap 100%, a request through Tor that
check.torproject.org confirmed as a Tor exit, and:

- through a proxy: no DNS at all and no packet other than loopback traffic
  (Tor to Lyrebird, Lyrebird to the forwarded proxy port);
- without a proxy: no DNS name other than those in the transport's own
  bridge arguments, and, for obfs4, TCP only to the bridge addresses.

The proxies were the local test proxies of E2. The password tests used
`p#ss "w0rd" \ x`.

| Transport | No proxy | SOCKS5 | SOCKS5 + password | HTTP CONNECT | HTTP CONNECT + password |
|-----------|----------|--------|-------------------|--------------|-------------------------|
| obfs4 | passed | passed | passed | passed | passed |
| meek_lite | passed | passed | passed | passed | passed |
| Snowflake | passed: a confirmed Tor exit in 3 of 4 runs, including the final run on the rc1 code; in the other, bootstrap reached 100% but the first request through Tor failed | **failed**: Snowflake asked the SOCKS5 proxy for UDP (`UDP ASSOCIATE`), which the proxy refused; no traffic left outside the proxy | **failed** (first matrix) | **failed**: no bootstrap; no traffic left outside the proxy | **failed** (first matrix) |
| WebTunnel | **not tested**: no WebTunnel bridge line was available (the Moat built-in list, S30, has none) | not tested | not tested | not tested | not tested |

Only the combinations marked "passed" are allowed (`tornet/combos.py`).
TorNet refuses all others with a message, including every WebTunnel
combination, which is therefore **experimental, not verified** and
unavailable in 3.0.0rc1.

What each transport sent outside Tor without a proxy (all runs):

| Transport | DNS lookups | Direct connections |
|-----------|-------------|--------------------|
| obfs4 | none | TCP to the bridge addresses only |
| meek_lite | 1 name, the `front=` domain | TLS to the CDN address of that name |
| Snowflake | 7 names from `fronts=` and `ice=` (broker front domains, STUN servers) | TLS to the broker CDN; UDP to STUN servers and WebRTC peers |

Notes:

- The first full matrix had two problems in the test itself: it counted
  Tor-to-Lyrebird loopback traffic as a leak, and it counted reply packets
  as destinations. Both were fixed, and every combination listed as
  "passed" was rerun and passed with the fixed checks. In the first matrix,
  obfs4 through SOCKS5 stopped at bootstrap 72%; it passed on rerun.
- Every password combination failed in the first matrix. The cause is
  described in E3b; after the fix every password combination above passed.

Reliability in the final rc1 runs (obfs4, 3 built-in bridges, no proxy,
from source and from the installed wheel): 5 of 8 starts connected in about
140 s; 3 stopped at 25-72 % after 300 s. In the two failed runs before the
log level change, Tor's warn log showed Lyrebird reporting "general SOCKS
server failure" for a bridge, that is, it could not reach the bridge (the
third run logged errors only). TorNet reported NOT CONNECTED (exit 9)
and stopped Tor each time.

## Proxy passwords with bridges (E3b)

With bridges, Tor does not log in to the upstream proxy itself. It starts
Lyrebird with `TOR_PT_PROXY`, which the PT specification defines as "a URI
[RFC3986] of the format `<proxy_type>://[<user_name>[:<password>][@]<ip>:<port>`"
(S24). In an RFC 3986 URI, characters such as space, `#`, `/`, `?` and `%`
must be percent-encoded inside the user name and password.

Tor 0.4.9.18 builds this value with
`tor_asprintf(&uri, "socks5://%s:%s@%s:%d", options->Socks5ProxyUsername, options->Socks5ProxyPassword, ...)`
and `tor_asprintf(&uri, "http://%s@%s:%d", options->HTTPSProxyAuthenticator, ...)`,
without escaping (`get_pt_proxy_uri()` in `src/feature/client/transports.c`,
<https://gitlab.torproject.org/api/v4/projects/tpo%2Fcore%2Ftor/repository/files/src%2Ffeature%2Fclient%2Ftransports.c/raw?ref=tor-0.4.9.18>,
HTTP 200, `25e19550d24b6149`).

Measured on 2026-12-27 for 34 characters (space ``# " \ ' : @ / ? % & = + ; , $ ! * ( ) [ ] { } < > | ` ^ ~ - . _ é``),
each alone in the password `ab?cd`, with SOCKS5 and HTTP:

1. **TorNet to Tor.** A transport stub recorded the `TOR_PT_PROXY` value
   Tor produced from TorNet's torrc. Tor copied the credentials byte for
   byte, with no escaping (68 of 68 runs).
2. **Tor to Lyrebird, unencoded.** With the raw password, Lyrebird exited
   without `PROXY DONE` for 17 characters: space, `" # / < > ? [ \ ] ^ ` { | }`
   and `é`. With `%` it accepted the value but decodes `%cd` as an escape,
   so it would send a different password.
3. **Lyrebird to the proxy, encoded.** TorNet now percent-encodes the proxy
   user name and password when, and only when, bridges are used. A real
   proxy holding the exact password logged `AUTH ok` in 68 of 68 runs (34
   characters, SOCKS5 and HTTP), through Lyrebird and a built-in obfs4
   bridge.

So the limit is upstream (Tor does not escape what the PT spec requires to
be a URI), and TorNet works around it without restricting characters. If a
future Tor escapes the value itself, the password would be encoded twice,
the proxy would refuse it, and `start` would report NOT CONNECTED; it would
not leak. Without bridges Tor logs in itself and TorNet writes the password
unchanged (E2).

## Podman container: test results (E4)

Rootless Podman 6.2.1 on Fedora, image built from `Containerfile` with
`podman build --format docker` (Podman keeps `HEALTHCHECK` only in that
format), 2026-12-27.

| Check | Result |
|-------|--------|
| User | `uid=10001(tornet)`; Tor runs as the same user. |
| Listener and policy, pasta networking (rootless default) | Tor listened on the container's own address only (`192.168.1.43:9350`, pasta's copy of the host address). Tor's running configuration: `SocksPolicy accept 192.168.1.43/32,reject *`. |
| Listener and policy, bridge networking | `SocksPort 10.89.0.2:9350`, `SocksPolicy accept 10.89.0.2/32,reject *`. |
| Host through the published port (`-p 127.0.0.1:...:9350`) | check.torproject.org reported `"IsTor":true` (pasta and bridge networking). The host's only listener for the port was `127.0.0.1`. |
| Another container on the same Podman network | Its TCP connection reached Tor, which closed it before the SOCKS reply. Tor's log: "Denying socks connection from untrusted address 10.89.0.3." |
| Another container, pasta networking, or on another network | Could not connect: refused, both to the host's addresses (`host.containers.internal`) and to the TorNet container's address. |
| A LAN client | **Simulated**: a connection to the host's LAN address and the published port was refused, because the port is bound to `127.0.0.1` only. It came from the host itself, not from a second device; **not verified from a real second device**. |
| Health check | `tornet status --quiet`: unhealthy (exit 1) during bootstrap, healthy at 100%. |
| `podman stop` | The container exits 0 in under one second and Tor is shut down, also during bootstrap. |
| No network (`--network none`) | `tornet: The container has no IPv4 network; cannot choose a SOCKS address.`, exit 2. |
| Bridges inside the container | Refused: the image contains no Lyrebird (Debian trixie has no Lyrebird package). |

**Where the policy address comes from.** Rootless Podman delivers
connections from the published port with the container's own address as
the source. For pasta this is documented: "Connections from loopback to
loopback on the host will appear to come from the target namespace's
public address within the guest" (pasta(1), passt 0^20261204, "Handling of
local traffic in pasta"), and it was measured for both pasta and bridge
networking. TorNet reads that address when the container starts
(`tornet start --container`), never at build time.

**Host address changes.**

- **Simulated, not verified on a real host:** in a private network
  namespace acting as the host, pasta was started while the host address
  was `10.1.0.5`, which was then changed to `10.1.0.9`. The guest kept
  `10.1.0.5`, and forwarded connections still came from `10.1.0.5`. So the
  policy set at start stays valid while the container runs.
- Starting the image with a different pasta address (`-a 10.77.0.5`)
  produced `SocksPolicy accept 10.77.0.5/32,reject *` and worked from the
  host. A restarted container read its address again.
- Not verified: changing the address of a real host while the container
  runs.

Tor's own log inside the container (`~/.local/share/tornet/tor/notice.log`,
mode 0600) records the address of refused clients, even with
`SafeLogging 1`.
