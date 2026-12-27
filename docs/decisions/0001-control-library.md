# 0001: Tor control library

- Status: accepted by the maintainer, 2026-12-27
- Scope: TorNet 3.0 (Linux, Python 3.11 or newer)

## Context

TorNet 3.0 needs the Tor control protocol for a small set of operations:
SAFECOOKIE authentication, reading the bootstrap phase, reading the SOCKS
listeners and the Tor PID, `SIGNAL NEWNYM`, `SIGNAL SHUTDOWN`, and
`STATUS_CLIENT` events (see [../tor-reference.md](../tor-reference.md)).
Control access is security-sensitive, because whoever controls Tor can
reconfigure it, so the library choice matters.

## Options compared

Facts below were read on 2026-12-27 from the sources listed in
[../sources.md](../sources.md).

| | Stem | aiostem | Own minimal client |
|---|---|---|---|
| Maintainer | The Tor Project | One developer (GitHub contributors API lists 1) | TorNet |
| Maintenance status | Its own home page says: "**Stem is mostly unmaintained.**" (S9) | Active. Last release 0.4.7 on 2026-02-14, last commit 2026-07-14 (S19, S20) | Our responsibility |
| Latest release on PyPI | 1.8.2, uploaded 2023-06-06 (S19) | 0.4.7, uploaded 2026-02-14 (S19) | n/a |
| Repository activity | Last commit 2024-05-13, 48 open issues. A `1.8.3` tag dated 2024-02-08 exists on GitHub but is not on PyPI and has no GitHub release (S20) | 0 open issues (S20) | n/a |
| License | LGPL-3.0 (S20) | MIT (S20) | MIT |
| Runtime dependencies | None (S19) | `cryptography`, `pydantic`, plus `typing_extensions` on Python < 3.11 (S19) | None |
| API style | Synchronous, which fits a CLI | asyncio only. Describes itself as "an alternative to the community-maintained stem controller" (S11) | Our choice |
| SAFECOOKIE support | Yes: `stem.connection.authenticate_safecookie()` (S10, line 844) | Listed in its documentation as an "Authentication" topic (S11); the exact API was **not verified** | Must be written and reviewed |
| Works on this machine | Stem 1.8.2 imports on CPython 3.15.3 (checked locally) | aiostem 0.4.7 imports on CPython 3.15.3 (checked locally) | n/a |

## Decision

**Use Stem 1.8.2, behind a TorNet `ControlClient` interface.**

- All Tor control access goes through `ControlClient`. No other TorNet module
  imports Stem.
- `ControlClient` connects only to a Unix socket, or to a TCP address that is
  loopback. Anything else is refused before connecting.
- Authenticate **only** with `stem.connection.authenticate_safecookie()`.
  Stem's generic `authenticate()` tries several methods in turn, including
  the deprecated `COOKIE` method (S10, lines 563–590). The control spec says
  COOKIE "is almost never safe to use" and has been deprecated (S5). So
  TorNet must not call the generic function.
- Read the cookie path from PROTOCOLINFO, and refuse a cookie file that is not
  exactly 32 bytes, as the control spec requires (S3).
- Pin Stem to an exact version and record its hash in the lock or constraints
  file used for releases.

## Consequences

- No new runtime dependencies beyond Stem itself, and a synchronous API that
  suits the CLI.
- TorNet depends on a library its own authors call mostly unmaintained.
  Fixes may never come upstream, and new Python versions may break it.
- Because Stem is used only inside `ControlClient`, replacing it touches one
  module and its tests.

## When to revisit

Replace Stem with aiostem or a minimal in-house client if any of these
happen:

1. Stem fails to import or to work on a Python version TorNet supports.
2. A security issue in Stem affects TorNet and is not fixed upstream.
3. TorNet needs a control feature that Stem lacks or implements incorrectly.

The test suite for `ControlClient` will run against a fake control server
and against a real Tor, so a replacement can be checked against the same
tests.

## Not verified

- Whether Stem 1.8.2 works on every Python version TorNet 3.0 will support
  (3.11 and newer). Only the import on 3.15.3 was checked. This will be tested
  in Phase 2.
- aiostem's SAFECOOKIE API details and its security track record.
