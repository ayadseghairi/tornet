"""Requests must go through Tor's SOCKS port with remote DNS (socks5h),
and environment proxy settings must not change that."""
import ast
import os

import pytest
import requests
from requests.adapters import HTTPAdapter

from tornet import tornet as tn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECTED = "socks5h://127.0.0.1:9050"


def test_proxies_use_socks5h():
    assert tn.tor_proxies() == {"http": EXPECTED, "https": EXPECTED}


def test_session_ignores_environment():
    assert tn.tor_session().trust_env is False


@pytest.mark.parametrize("env", [
    {"HTTPS_PROXY": "http://attacker.invalid:8080"},
    {"ALL_PROXY": "socks5://attacker.invalid:1080"},
    {"NO_PROXY": "*"},
    {"no_proxy": "api.ipify.org"},
])
def test_environment_cannot_change_route(monkeypatch, env):
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    seen = []

    def fake_send(self, request, **kwargs):
        seen.append((request.url, kwargs.get("proxies")))
        raise requests.ConnectionError("stop here")

    monkeypatch.setattr(HTTPAdapter, "send", fake_send)
    assert tn.get_ip_via_tor() is None
    assert len(seen) == 1
    url, proxies = seen[0]
    assert url.startswith("https://api.ipify.org")
    assert proxies["https"] == EXPECTED


def test_no_plain_socks5_left_in_code_or_docs():
    # The imported module (repo or installed copy) plus the docs.
    for rel in [tn.__file__, "README.md", "index.html"]:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            text = f.read()
        # Client examples must use socks5h:// (DNS through Tor). The only
        # allowed socks5:// is the 3.0 upstream-proxy option, which takes an
        # IP address for Tor itself, not a client proxy URL.
        assert "socks5://" not in text.replace("tornet start --proxy socks5://", ""), rel
        assert "--socks5 " not in text, rel


def test_socks_extra_is_declared():
    with open(os.path.join(ROOT, "setup.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    reqs = None
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == "install_requires":
            reqs = ast.literal_eval(node.value)
    assert reqs is not None and "requests[socks]" in reqs
