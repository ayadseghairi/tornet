# Security policy

TorNet helps people reach the Tor network, sometimes from censored networks
where a security bug can put someone at real risk. Please report security
problems privately, so they can be fixed before they are public.

## Supported versions

| Version | Supported |
|---------|-----------|
| 2.2.2 | Yes: security fixes |
| 2.2.1 and earlier | No. These have known security problems; upgrade to 2.2.2. |
| 3.0 (in development, `tornet-3.0` branch) | Reports welcome |

## How to report a vulnerability privately

Use GitHub's private vulnerability reporting:

1. Open <https://github.com/ayadseghairi/tornet/security>.
2. Click **Report a vulnerability**.
3. Fill in the form.

Only the maintainer can see the report. GitHub's documentation describes the
process: <https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability>.

If that form is not available, or you cannot use GitHub, email the
maintainer: **seghiri.ayad@univ-khenchela.dz**. Ordinary email is not
end-to-end encrypted, so keep the details to what is needed and follow the
advice below.

**Please do not open a public issue, pull request or discussion for a
security problem.**

## What counts as a security problem

Anything that breaks the goals in the
[threat model](docs/threat-model.md), for example:

- Traffic or DNS lookups that leave the machine outside Tor when TorNet says
  they go through Tor, or any fallback to a direct connection.
- TorNet reporting "connected" when Tor is not.
- Bridge lines, cookies, passwords or real IP addresses showing up in logs,
  errors or output.
- A Tor control or SOCKS port that other users or other machines can reach.
- Config or data files that other users can read.
- TorNet stopping or reconfiguring system Tor, or running privileged commands
  the user did not approve.

## Protect yourself when you report

- **Do not include real bridge lines, your real IP address, or anything that
  identifies you or your location.** Replace them with placeholders such as
  `obfs4 192.0.2.1:443 <FINGERPRINT> cert=<REDACTED> iat-mode=0`.
- If you are in a place where using Tor or reporting this is dangerous,
  consider sending the report from Tor Browser.
- `tornet diagnose` output (in 3.0) is designed to contain no secrets. Check
  it before attaching it anyway.

## What happens next

TorNet is maintained by volunteers, so response times are best effort.
The maintainer will confirm receipt, investigate, and work with you on a fix
and a disclosure date. Fixes are released as a new version, with the issue
described in the changelog. You will be credited if you want to be.
