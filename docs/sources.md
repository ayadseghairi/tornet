# Sources

Every source cited in the TorNet 3.0 design documents, with when it was
opened and what came back. "Opened" means the page or file was downloaded
and its text was read; the SHA-256 prefix identifies the exact copy read.
Anything not backed by a source in the **Opened** table is marked
"not verified" where it is used.

All sources were opened on 2026-12-27 (UTC). S23 is a local file.

## Opened

| ID | Source | HTTP | SHA-256 (first 16) |
|----|--------|------|--------------------|
| S1 | Tor manual source, tag `tor-0.4.9.18`, via the GitLab API: <https://gitlab.torproject.org/api/v4/projects/tpo%2Fcore%2Ftor/repository/files/doc%2Fman%2Ftor.1.txt/raw?ref=tor-0.4.9.18> | 200 | `f7075ae2ad55fbed` |
| S2 | Tor control spec, index: <https://spec.torproject.org/control-spec/> | 200 | `7e413e616beec876` |
| S3 | Tor control spec, commands: <https://spec.torproject.org/control-spec/commands.html> | 200 | `f4c5767c363fca98` |
| S4 | Tor control spec, replies and events: <https://spec.torproject.org/control-spec/replies.html> | 200 | `2a848223683dccc8` |
| S5 | Tor control spec, implementation notes: <https://spec.torproject.org/control-spec/implementation-notes.html> | 200 | `1f67c1cd23439724` |
| S6 | Tor control spec, protocol outline: <https://spec.torproject.org/control-spec/protocol-outline.html> | 200 | `02a7b52169b28ed8` |
| S7 | Tor control spec, message format: <https://spec.torproject.org/control-spec/message-format.html> | 200 | `a14304d9f01e773c` |
| S8 | Pluggable transport spec, index: <https://spec.torproject.org/pt-spec/> | 200 | `2df81915e3e8b16f` |
| S9 | Stem home page: <https://stem.torproject.org/> | 200 | `d7c3eb378f528055` |
| S10 | Stem 1.8.2 `stem/connection.py`: <https://raw.githubusercontent.com/torproject/stem/1.8.2/stem/connection.py> (byte-identical to the stem 1.8.2 wheel from PyPI) | 200 | `fe0fb448978a815b` |
| S11 | aiostem documentation: <https://aiostem.readthedocs.io/en/latest/> | 200 | `e730f26dfbc25185` |
| S12 | Lyrebird README (main), via the GitLab API: <https://gitlab.torproject.org/api/v4/projects/tpo%2Fanti-censorship%2Fpluggable-transports%2Flyrebird/repository/files/README.md/raw?ref=main> | 200 | `e21fff7f6dde6401` |
| S13 | Lyrebird man page (main): <https://gitlab.torproject.org/api/v4/projects/tpo%2Fanti-censorship%2Fpluggable-transports%2Flyrebird/repository/files/doc%2Flyrebird.1/raw?ref=main> | 200 | `3afc2edad1308e6a` |
| S14 | Lyrebird obfs4 transport source (main), `transports/obfs4/obfs4.go`: <https://gitlab.torproject.org/api/v4/projects/tpo%2Fanti-censorship%2Fpluggable-transports%2Flyrebird/repository/files/transports%2Fobfs4%2Fobfs4.go/raw?ref=main> | 200 | `5fbdfedcced3f6bd` |
| S15 | Lyrebird obfs4 protocol spec (main): <https://gitlab.torproject.org/api/v4/projects/tpo%2Fanti-censorship%2Fpluggable-transports%2Flyrebird/repository/files/doc%2Fobfs4-spec.txt/raw?ref=main> | 200 | `cdffd307a68ba861` |
| S16 | PEP 668: <https://peps.python.org/pep-0668/> | 200 | `852c19907139671f` |
| S17 | pipx documentation: <https://pipx.pypa.io/stable/> | 200 | `2436499397912e7c` |
| S18 | GitHub Docs, privately reporting a security vulnerability: <https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability> | 200 | `dc5987241bb911b5` |
| S19 | PyPI JSON API for `stem` and `aiostem`: <https://pypi.org/pypi/stem/json>, <https://pypi.org/pypi/aiostem/json> | 200 | (not hashed) |
| S20 | GitHub REST API for `torproject/stem` and `morian/aiostem` (repository metadata, tags, commits, contributors) | 200 | (not hashed) |
| S21 | GitHub issues #9, #10 and #15 of `ayadseghairi/tornet`, read with `gh issue view` | 200 | (not hashed) |
| S22 | RFC 1928, SOCKS Protocol Version 5: <https://www.rfc-editor.org/rfc/rfc1928.txt> | 200 | `ddc2916419a52bed` |
| S23 | OpenSSH `ssh(1)` manual page, installed locally from `openssh-clients-10.6p1-1.fc45` (rendered with `man ssh`) | local file | `a16e4e5d5e4e86c0` |
| S24 | Pluggable Transport spec, configuration environment (`TOR_PT_CLIENT_TRANSPORTS`, `TOR_PT_PROXY`, `TOR_PT_EXIT_ON_STDIN_CLOSE`): <https://spec.torproject.org/pt-spec/configuration-environment.html> | 200 | `17887cbefd762047` |
| S25 | Pluggable Transport spec, IPC (`CMETHOD`, `CMETHOD-ERROR`, `CMETHODS DONE`, `PROXY DONE`, `PROXY-ERROR`, `STATUS`): <https://spec.torproject.org/pt-spec/ipc.html> | 200 | `dc1421028fb00cef` |
| S26 | Pluggable Transport spec, per-connection arguments: <https://spec.torproject.org/pt-spec/per-connection-args.html> | 200 | `c2d235e1b016d6e2` |
| S27 | Pluggable Transport spec, anonymity considerations: <https://spec.torproject.org/pt-spec/anonymity-considerations.html> | 200 | `6b4a996f46b87f36` |
| S28 | Lyrebird ChangeLog (main), via the GitLab API: <https://gitlab.torproject.org/api/v4/projects/tpo%2Fanti-censorship%2Fpluggable-transports%2Flyrebird/repository/files/ChangeLog/raw?ref=main> | 200 | `843ffd1b93154bef` |
| S29 | Tor Expert Bundle 16.0.4 for Linux x86_64: <https://dist.torproject.org/torbrowser/16.0.4/tor-expert-bundle-linux-x86_64-16.0.4.tar.gz>, checked with its `.asc` signature (good signature from the Tor Browser signing key `EF6E286DDA85EA2A4BA7DE684E2C6E8793298290`). Contains Lyrebird 0.10.0 and `pt_config.json` with the built-in bridges. | 200 | `a5ac5838df392c79` |
| S30 | Tor Project Moat API, built-in bridges: `POST https://bridges.torproject.org/moat/circumvention/builtin`, sent through Tor on 2026-12-27. It returned meek, meek-azure, obfs4 and snowflake bridges, and no webtunnel. | 200 | (not hashed; contains bridge lines) |

S1 was opened again at 2026-12-27T17:57:37Z for the `Socks5Proxy` options.
The copy was the same (same SHA-256 prefix).

## Experiments

Observed behaviour, not documentation. Each result holds for the Tor version
and setup listed. Other versions or setups are **not verified**.

| ID | What was run | Where the result is used |
|----|--------------|--------------------------|
| E1 | Tor 0.4.9.18 with `Socks5Proxy` in an isolated network namespace, with the traffic captured, on 2026-12-27. Six cases: proxy up, proxy stopped, wrong port, connection refused, a server that is not SOCKS, and a proxy hostname. Method and results: [tor-reference.md, Upstream SOCKS5 proxy](tor-reference.md#upstream-socks5-proxy-observed-behaviour-e1). | tor-reference.md, threat-model.md, requirements.md |

## Tried but not opened

These URLs did not return the document, so nothing in the design documents
relies on them.

| Source | Result |
|--------|--------|
| <https://gitlab.torproject.org/tpo/core/tor/-/raw/main/doc/man/tor.1.txt> | HTTP 403 ("Access limited"; GitLab blocks automated downloads) |
| <https://gitlab.torproject.org/tpo/core/tor/-/raw/tor-0.4.9.18/doc/man/tor.1.txt> | HTTP 403, same reason; S1 is the same file through the API |
| <https://raw.githubusercontent.com/torproject/tor/tor-0.4.9.18/doc/man/tor.1.txt> | HTTP 404; that GitHub repository calls itself "unofficial" and was last updated in 2024 |

## Opened but not useful

- <https://stem.torproject.org/api/connection.html> (HTTP 200, `69866828d7a224a9`):
  the page has a heading but no API text. S10 (the source code) is used instead.
- <https://tb-manual.torproject.org/bridges/> (HTTP 200, `e7a9bc2473439fe9`):
  it does not describe the obfs4 bridge line format. S1 and S14 are used instead.

## Browser links

The GitLab API links above (S1, S12–S15) return raw files. The same files
can be read in a browser at these links, which were **not opened** for this
review because GitLab blocks automated access:

- <https://gitlab.torproject.org/tpo/core/tor/-/blob/tor-0.4.9.18/doc/man/tor.1.txt>
- <https://gitlab.torproject.org/tpo/anti-censorship/pluggable-transports/lyrebird>
