"""Importing tornet must have no side effects (fix: test_sample.py removed)."""
import importlib
import os
import subprocess
import sys

import pytest
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_old_sample_script_is_gone():
    import tornet
    pkg_dir = os.path.dirname(os.path.abspath(tornet.__file__))
    assert not os.path.exists(os.path.join(pkg_dir, "test_sample.py"))


def test_import_runs_no_commands_and_no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError(f"side effect on import: {args!r}")

    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(requests.Session, "request", forbidden)
    monkeypatch.setattr(os, "system", forbidden)

    for name in [m for m in sys.modules if m == "tornet" or m.startswith("tornet.")]:
        del sys.modules[name]
    importlib.import_module("tornet")
    importlib.import_module("tornet.tornet")


def test_import_in_fresh_interpreter_prints_nothing():
    result = subprocess.run(
        [sys.executable, "-c", "import tornet"],
        cwd=ROOT, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_unused_installer_helper_is_gone():
    """tornet/utils.py (installed pip/requests/tor with sudo) was removed."""
    import importlib.util
    import tornet
    pkg_dir = os.path.dirname(os.path.abspath(tornet.__file__))
    assert not os.path.exists(os.path.join(pkg_dir, "utils.py"))
    assert importlib.util.find_spec("tornet.utils") is None
