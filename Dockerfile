# TorNet 2.2.2 container: UNSUPPORTED. It runs a plain Tor SOCKS proxy.
# It does NOT rotate IPs: the 2.x rotation loop needs a service manager
# (systemctl/service), which containers do not have. See DOCKER.md.
FROM python:3.13-slim-trixie

# Clients allowed to use the SOCKS port, besides localhost inside the
# container. Must match the compose network subnet (docker-compose.yml).
ARG SOCKS_ALLOW_SUBNET=10.203.57.0/24
ARG DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends tor \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY setup.py README.md ./
COPY tornet ./tornet
RUN pip install --no-cache-dir .

# Refuse a subnet that is not a private network of at most /16, so a typo
# cannot turn the container into an open proxy.
# SocksPolicy: entries not matched are ACCEPTED (tor(1), "SocksPolicy"),
# so the policy must end with "reject *".
RUN python3 -c "import ipaddress,sys; n=ipaddress.ip_network(sys.argv[1]); sys.exit(0 if n.version == 4 and n.is_private and n.prefixlen >= 16 else 'SOCKS_ALLOW_SUBNET must be a private IPv4 network, /16 or smaller')" "$SOCKS_ALLOW_SUBNET" \
    && printf '%s\n' \
        "SocksPort 0.0.0.0:9050" \
        "SocksPolicy accept 127.0.0.1,accept ${SOCKS_ALLOW_SUBNET},reject *" \
        "Log notice stdout" \
        "DataDirectory /var/lib/tor" \
        "RunAsDaemon 0" \
        > /etc/tor/torrc

# The Debian tor package creates the debian-tor user and /var/lib/tor.
USER debian-tor

EXPOSE 9050
CMD ["tor", "-f", "/etc/tor/torrc"]
