"""Package name is python-tornet; one version everywhere; SOCKS extra declared."""
import ast
import os
import subprocess
import sys
try:
    from importlib import metadata
except ImportError:  # Python < 3.8
    metadata = None

import pytest

import tornet
from tornet import tornet as tn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def setup_keywords():
    with open(os.path.join(ROOT, "setup.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    call = next(n for n in ast.walk(tree)
                if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "setup")
    return {k.arg: k.value for k in call.keywords}


def test_distribution_name():
    assert ast.literal_eval(setup_keywords()["name"]) == "python-tornet"


def test_python_floor_is_3_7():
    assert ast.literal_eval(setup_keywords()["python_requires"]) == ">=3.7"


def test_versions_agree():
    assert tornet.__version__ == tn.VERSION == "2.2.2"


def test_cli_version_flag():
    out = subprocess.run([sys.executable, "-m", "tornet.tornet", "--version"],
                         cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert out.returncode == 0
    assert "2.2.2" in out.stdout


def test_docs_use_published_name():
    for rel in ["README.md", "index.html"]:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            text = f.read()
        assert "pip install tornet" not in text, rel
        assert "pip install python-tornet" in text, rel


def test_installed_metadata_matches():
    if metadata is None:
        pytest.skip("importlib.metadata needs Python 3.8+")
    try:
        dist = metadata.distribution("python-tornet")
    except metadata.PackageNotFoundError:
        pytest.skip("python-tornet is not installed in this environment")
    assert dist.version == tornet.__version__
    assert any(r.replace(" ", "") == "requests[socks]" for r in dist.requires or [])
