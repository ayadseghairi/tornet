# TorNet 3.0 container for rootless Podman.
#
#   podman build --format docker -t tornet .
#   podman run -d --name tornet -p 127.0.0.1:9350:9350 \
#       -v tornet-data:/home/tornet/.local/share/tornet tornet
#
# Tor runs as the unprivileged user "tornet". The SOCKS port is published on
# the host's 127.0.0.1 only. Inside the container Tor listens on the
# container's own address and accepts only that address (SocksPolicy); the
# address is read when the container starts ("tornet start --container").
# No pluggable transport binary is included: bridges are refused here.
FROM docker.io/library/python:3.13-slim-trixie

ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends tor \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin tornet

COPY pyproject.toml README.md LICENSE /src/
COPY tornet /src/tornet
RUN pip install --no-cache-dir --root-user-action=ignore /src && rm -rf /src

USER tornet
WORKDIR /home/tornet
EXPOSE 9350

# Healthy only when Tor reports bootstrap 100% (exit code 0).
HEALTHCHECK --interval=30s --timeout=15s --start-period=300s --retries=3 \
    CMD ["tornet", "status", "--quiet"]

CMD ["tornet", "start", "--foreground", "--container"]
