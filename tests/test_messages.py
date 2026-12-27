"""User-facing messages must not claim success after a failure, or anonymity."""
import subprocess

from tornet import tornet as tn


def _service_result(monkeypatch, returncode):
    monkeypatch.setattr(tn, "detect_service_manager", lambda: "systemctl")
    monkeypatch.setattr(
        tn, "run_cmd",
        lambda cmd, use_sudo=False, check=True: subprocess.CompletedProcess(
            cmd, returncode, "", "" if returncode == 0 else "refused"))


def test_failed_start_is_not_reported_as_started(monkeypatch, capsys):
    _service_result(monkeypatch, 1)
    assert tn.initialize_environment() is False
    out = capsys.readouterr().out
    assert "Tor service started" not in out
    assert "Could not start the Tor service" in out


def test_successful_start_is_reported(monkeypatch, capsys):
    _service_result(monkeypatch, 0)
    assert tn.initialize_environment() is True
    assert "Tor service started" in capsys.readouterr().out


def test_no_anonymity_claims_in_code():
    with open(tn.__file__, encoding="utf-8") as f:
        assert "anonym" not in f.read().lower()


def test_no_anonymity_claims_in_docs():
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(root, "index.html"), encoding="utf-8") as f:
        text = f.read().lower()
    assert "anonymized" not in text
    assert "anonymous api" not in text
