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

## torrc options

### Options TorNet 3.0 will set in managed mode

| Option | Planned use | What the source says | Source |
|--------|-------------|----------------------|--------|
| `DataDirectory DIR` | A private directory per managed instance, so it never shares state with system Tor. | "Store working data in DIR. Can not be changed while tor is running." | S1 line 485 |
| `SocksPort [address:]port\|unix:path\|auto [flags]` | `127.0.0.1:<port>`, with a fixed, configurable port that is never 9050. | Opens a port "for connections from SOCKS-speaking applications". `auto` lets Tor pick a port. It can be given several times. Default 9050. The manual warns that binding a non-localhost address "could leak your information to anybody watching your network, and allow anybody to use your computer as an open proxy". | S1 line 1486 |
| `ControlSocket Path` | A Unix control socket inside the instance's 0700 data directory, so no TCP control port is opened. | "Like ControlPort, but listens on a Unix domain socket, rather than a TCP socket. '0' disables ControlSocket. (Unix and Unix-like systems only.) (Default: 0)" | S1 line 452 |
| `CookieAuthentication 0\|1` | Set to 1. TorNet authenticates with SAFECOOKIE (see below). | With 1, Tor allows control connections from a process that "knows the contents of a file named "control_auth_cookie", which Tor will create in its data directory". "This authentication method should only be used on systems with good filesystem security." Default 0. | S1 line 462 |
| `CookieAuthFile Path` | Only if the cookie must live outside the data directory. Not planned by default. | "overrides the default location and file name for Tor's cookie file." | S1 line 469 |
| `Log minSeverity[-maxSeverity] stderr\|stdout\|syslog` (and the `file` form) | `notice` to a file inside the data directory. | Recognised levels: debug, info, notice, warn, err. "We advise using "notice" in most cases, since anything more verbose may provide sensitive information to an attacker who obtains the logs." | S1 line 695 |
| `SafeLogging 0\|1\|relay` | Leave at the default (1). Never set 0. | Scrubs "potentially sensitive strings from log messages (e.g. addresses)" by replacing them with `[scrubbed]`. "Tor may not heed this option when logging at log levels more verbose than Notice." Default 1. | S1 line 909 |
| `RunAsDaemon 0\|1` | 0. TorNet supervises the process itself. | "If 1, Tor forks and daemonizes to the background." "Can not be changed while tor is running." Default 0. | S1 line 903 |
| `PidFile FILE` | A PID file in the data directory, used with the control socket to find and verify a running instance. | "On startup, write our PID to FILE. On clean shutdown, remove FILE." | S1 line 872 |
| `UseBridges 0\|1` | 1 when the user has added bridges. | Tor will "fetch descriptors for each bridge listed in the "Bridge" config lines, and use these relays as both entry guards and directory guards." Default 0. | S1 line 1731 |
| `Bridge [transport] IP:ORPort [fingerprint]` | One line per obfs4 bridge the user added. | With UseBridges, Tor uses that relay as a bridge. If `transport` is given, "it must match a ClientTransportPlugin line". "Tor passes any "key=val" settings to the pluggable transport proxy as per-connection arguments". | S1 line 1076 |
| `ClientTransportPlugin transport exec path-to-binary [options]` | `ClientTransportPlugin obfs4 exec <path to lyrebird>`. | In this form Tor "launches the pluggable transport proxy executable in path-to-binary using options as its command-line options, and forwards its traffic to it." | S1 line 347 |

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
| `SocksPolicy` | Only used by the Docker image (loopback publishing). The manual says "Any address not matched by some entry in the policy is accepted", so a policy must end with a reject-all rule. | S1 line 1480 |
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
