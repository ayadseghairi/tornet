"""The container must not be an open proxy, and must not claim to rotate IPs."""
import ipaddress
import os
import re

import pytest

yaml = pytest.importorskip("yaml")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_RE = re.compile(r"^\$\{TORNET_SUBNET:-([0-9./]+)\}$")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


@pytest.fixture(scope="module")
def compose():
    return yaml.safe_load(read("docker-compose.yml"))


def test_ports_published_on_loopback_only(compose):
    for name, svc in compose["services"].items():
        for port in svc.get("ports", []):
            assert str(port).startswith("127.0.0.1:"), (name, port)


def compose_subnet(compose):
    raw = compose["networks"]["tornet_net"]["ipam"]["config"][0]["subnet"]
    return DEFAULT_RE.match(raw).group(1)


def dockerfile_subnet():
    return re.search(r"^ARG SOCKS_ALLOW_SUBNET=(\S+)$", read("Dockerfile"), re.M).group(1)


def test_subnets_agree_and_are_private(compose):
    svc = compose["services"]["tornet"]
    build_arg = DEFAULT_RE.match(svc["build"]["args"]["SOCKS_ALLOW_SUBNET"]).group(1)
    assert build_arg == compose_subnet(compose) == dockerfile_subnet()
    net = ipaddress.ip_network(build_arg)
    assert net.is_private and net.prefixlen >= 16
    assert svc["networks"] == ["tornet_net"]


def test_socks_policy_rejects_everything_else():
    df = read("Dockerfile")
    policy = re.search(r'"SocksPolicy ([^"]+)"', df).group(1)
    rules = [r.strip() for r in policy.split(",")]
    # tor(1): addresses matched by no entry are accepted, so the last rule
    # must reject all.
    assert rules[-1] == "reject *"
    assert "accept *" not in rules
    assert rules[:-1] == ["accept 127.0.0.1", "accept ${SOCKS_ALLOW_SUBNET}"]


def test_container_does_not_run_rotation_or_sudo():
    df = read("Dockerfile")
    assert "sudo" not in df
    assert 'CMD ["tor", "-f", "/etc/tor/torrc"]' in df
    assert "--interval" not in df and "--count" not in df
    assert re.search(r"^USER debian-tor$", df, re.M)


def test_docs_say_unsupported_and_no_rotation():
    doc = read("DOCKER.md")
    assert "not supported in TorNet 2.2.2" in doc
    assert "does not rotate IP addresses" in doc
    assert "4000" not in doc
    assert "--socks5-hostname" in doc
