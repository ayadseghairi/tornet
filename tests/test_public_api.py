"""The documented public API must import and behave as documented."""
import tornet
from tornet import tornet as tn


def test_documented_imports_work():
    from tornet import ma_ip, change_ip, initialize_environment, change_ip_repeatedly  # noqa: F401
    from tornet import get_current_ip  # noqa: F401


def test_ma_ip_is_get_current_ip():
    assert tornet.ma_ip is tornet.get_current_ip is tn.get_current_ip


def test_ma_ip_fails_closed(monkeypatch):
    monkeypatch.setattr(tn, "get_ip_via_tor", lambda: None)
    assert tornet.ma_ip() is None
