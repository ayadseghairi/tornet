"""--ip and get_current_ip() must never fall back to a direct connection."""
import socket
import subprocess
import sys
import os

import pytest
import requests
from requests.adapters import HTTPAdapter

from tornet import tornet as tn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def tor_down(monkeypatch):
    """Every send fails, as if nothing listens on 127.0.0.1:9050."""
    calls = []

    def fake_send(self, request, **kwargs):
        calls.append(kwargs.get("proxies"))
        raise requests.ConnectionError("SOCKS proxy unreachable")

    monkeypatch.setattr(HTTPAdapter, "send", fake_send)
    # Even if a tor process exists, the result must not depend on it.
    monkeypatch.setattr(tn, "is_tor_running", lambda: False)
    return calls


def test_direct_fallback_removed():
    assert not hasattr(tn, "get_ip_direct")


def test_get_current_ip_returns_none_without_direct_request(tor_down):
    assert tn.get_current_ip() is None
    assert tor_down, "no request attempted"
    for proxies in tor_down:
        assert proxies and proxies["https"].startswith("socks5h://127.0.0.1:9050")


def test_cli_ip_exits_nonzero_and_prints_no_ip(tor_down, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["tornet", "--ip"])
    with pytest.raises(SystemExit) as exc:
        tn.main()
    assert exc.value.code == 12
    out = capsys.readouterr().out
    assert "Your IP address is" not in out
    assert "Not falling back to a direct connection" in out
    for proxies in tor_down:
        assert proxies["https"].startswith("socks5h://")


def test_cli_ip_prints_tor_ip_on_success(monkeypatch, capsys):
    monkeypatch.setattr(tn, "get_ip_via_tor", lambda: "203.0.113.7")
    monkeypatch.setattr(sys, "argv", ["tornet", "--ip"])
    tn.main()
    assert "203.0.113.7" in capsys.readouterr().out


def _port_open(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


@pytest.mark.skipif(_port_open(9050), reason="something listens on 127.0.0.1:9050")
def test_real_cli_with_nothing_on_9050_fails_closed():
    """End to end, no mocks: only a local connection to 127.0.0.1:9050 is tried."""
    result = subprocess.run(
        [sys.executable, "-m", "tornet.tornet", "--ip"],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 12
    assert "Your IP address is" not in result.stdout
