"""TorNet must not make clear-text or direct requests (e.g. to Google)."""
import ast
import os
import sys

import requests
from requests.adapters import HTTPAdapter

from tornet import tornet as tn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_google_check_removed():
    assert not hasattr(tn, "check_internet_connection")
    with open(os.path.join(ROOT, "tornet", "tornet.py"), encoding="utf-8") as f:
        assert "google" not in f.read().lower()


def test_no_module_level_requests_calls():
    """All HTTP goes through tor_session(); no bare requests.get/post/etc."""
    with open(os.path.join(ROOT, "tornet", "tornet.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
                and node.value.id == "requests"
                and node.attr in {"get", "post", "head", "put", "request"}):
            raise AssertionError(f"bare requests.{node.attr} at line {node.lineno}")


def test_main_start_makes_only_tor_routed_requests(monkeypatch):
    """Run the default start path with services and sleeps stubbed out."""
    sent = []

    def fake_send(self, request, **kwargs):
        sent.append((request.url, kwargs.get("proxies")))
        raise requests.ConnectionError("stop")

    monkeypatch.setattr(HTTPAdapter, "send", fake_send)
    monkeypatch.setattr(tn, "is_tor_installed", lambda: True)
    monkeypatch.setattr(tn, "service_action", lambda action: None)
    monkeypatch.setattr(tn.time, "sleep", lambda s: None)
    monkeypatch.setattr(tn, "write_pidfile", lambda: None, raising=False)
    monkeypatch.setattr(tn, "remove_pidfile", lambda: None, raising=False)
    monkeypatch.setattr(sys, "argv", ["tornet", "--interval", "1", "--count", "1"])
    tn.main()
    assert sent, "expected one IP check through Tor"
    for url, proxies in sent:
        assert "google" not in url
        assert proxies["https"].startswith("socks5h://127.0.0.1:9050")
