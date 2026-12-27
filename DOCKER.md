# Docker (unsupported in 2.2.2)

**The container is not supported in TorNet 2.2.2.** It runs a plain Tor
SOCKS proxy. **It does not rotate IP addresses**: the 2.x rotation loop
needs a service manager (`systemctl` or `service`), which containers do
not have. Container support is planned for TorNet 3.0.

## What the container does

- Runs `tor` as the unprivileged `debian-tor` user, in the foreground.
- Publishes the SOCKS port on the host's loopback only:
  `127.0.0.1:9050`. It is not reachable from your LAN or the internet.
- Inside the container, Tor has to listen on all of the container's
  interfaces, or the published port could not reach it. To keep that safe,
  `SocksPolicy` accepts only `127.0.0.1` and the compose network subnet
  (default `10.203.57.0/24`), and rejects everything else.

Only traffic from applications you configure to use this SOCKS port goes
through Tor. Everything else on your machine connects directly.

Tested for 2.2.2 with Podman only: the image builds, Tor runs as
`debian-tor`, and the policy accepts the subnet and refuses other
networks. Reaching the port from the host through Docker's `127.0.0.1`
publish has not been tested. If Docker's connections arrive from an address
outside the subnet, Tor refuses them (it fails closed, not open).

## Run

```bash
docker compose up -d --build
docker compose logs -f     # wait for "Bootstrapped 100% (done): Done"
```

If `10.203.57.0/24` collides with one of your networks, pick another
private subnet (a /16 or smaller) and pass it to both build and run:

```bash
TORNET_SUBNET=10.77.0.0/24 docker compose up -d --build
```

## Use

Configure applications to use SOCKS5 at `127.0.0.1:9050`, and let the proxy
resolve hostnames (otherwise DNS lookups leak outside Tor):

- curl: `curl --socks5-hostname 127.0.0.1:9050 https://check.torproject.org/api/ip`
- Firefox: Settings → Network Settings → Manual proxy, SOCKS Host `127.0.0.1`,
  Port `9050`, SOCKS v5, and tick **Proxy DNS when using SOCKS v5**.
  For browsing, Tor Browser is much safer than a proxied normal browser.

## Stop

```bash
docker compose down
```
