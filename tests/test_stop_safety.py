"""Ctrl+C and --stop must never stop system Tor or kill processes by name."""
import os
import signal
import subprocess
import sys
import textwrap
import time

import pytest

from tornet import tornet as tn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def runtime(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setattr(tn, "_own_pidfile", None)
    return tmp_path / "tornet"


@pytest.fixture
def no_commands(monkeypatch):
    """Record (and block) any subprocess or os.kill call."""
    calls = []

    def rec(name):
        def f(*args, **kwargs):
            calls.append((name, args))
            return subprocess.CompletedProcess(args, 0, "", "")
        return f

    monkeypatch.setattr(subprocess, "run", rec("run"))
    monkeypatch.setattr(subprocess, "Popen", rec("Popen"))
    monkeypatch.setattr(tn.os, "kill", rec("kill"))
    return calls


def write_fake_pidfile(runtime_dir, pid, start):
    runtime_dir.mkdir(mode=0o700, exist_ok=True)
    path = runtime_dir / f"loop-{pid}.pid"
    path.write_text(f"{pid} {start}\n")
    return path


def flat(calls):
    return " ".join(str(c) for c in calls)


def test_source_has_no_pkill_or_service_stop():
    with open(os.path.join(ROOT, "tornet", "tornet.py"), encoding="utf-8") as f:
        src = f.read()
    assert "pkill" not in src
    assert 'service_action("stop")' not in src


def test_ctrl_c_only_exits(runtime, no_commands, capsys):
    with pytest.raises(SystemExit) as exc:
        tn.signal_handler(signal.SIGINT, None)
    assert exc.value.code == 128 + signal.SIGINT
    assert no_commands == []


def test_cli_stop_runs_no_service_or_pkill(runtime, no_commands, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["tornet", "--stop"])
    tn.main()
    assert "systemctl" not in flat(no_commands)
    assert "pkill" not in flat(no_commands)
    assert "service" not in flat(no_commands)
    out = capsys.readouterr().out
    assert "Tor itself was not stopped" in out


def test_runtime_dir_is_private(runtime):
    path = tn.runtime_dir()
    assert oct(os.stat(path).st_mode & 0o777) == "0o700"


def test_pidfile_is_private_and_removed(runtime):
    tn.write_pidfile()
    path = tn._own_pidfile
    assert oct(os.stat(path).st_mode & 0o777) == "0o600"
    pid, start = open(path).read().split()
    assert int(pid) == os.getpid() and int(start) == tn.proc_start_time(os.getpid())
    tn.remove_pidfile()
    assert not os.path.exists(path)


def test_stale_pid_is_not_signalled(runtime, no_commands):
    pid = 2 ** 23  # above the kernel's PID_MAX_LIMIT (2**22): cannot exist
    path = write_fake_pidfile(runtime, pid, 12345)
    tn.stop_services()
    assert not [c for c in no_commands if c[0] == "kill"]
    assert not path.exists()


def test_other_users_process_is_not_signalled(runtime, no_commands):
    if os.getuid() == 0:
        pytest.skip("running as root: pid 1 has the same uid")
    path = write_fake_pidfile(runtime, 1, tn.proc_start_time(1))
    tn.stop_services()
    assert not [c for c in no_commands if c[0] == "kill"]
    assert not path.exists()


def test_reused_pid_wrong_program_is_not_signalled(runtime, monkeypatch):
    """Live process, same user, matching start time, but not tornet."""
    sleeper = subprocess.Popen(["sleep", "30"])
    try:
        time.sleep(0.1)
        kills = []
        monkeypatch.setattr(tn.os, "kill", lambda *a: kills.append(a))
        path = write_fake_pidfile(runtime, sleeper.pid, tn.proc_start_time(sleeper.pid))
        tn.stop_services()
        assert kills == []
        assert not path.exists()
        assert sleeper.poll() is None
    finally:
        monkeypatch.undo()  # os.kill was patched process-wide
        sleeper.kill()
        sleeper.wait()


def _spawn_fake_tornet(tmp_path, runtime_dir):
    """A real process whose argv[1] is named 'tornet' and that writes a pidfile."""
    script = tmp_path / "bin" / "tornet"
    script.parent.mkdir()
    script.write_text(textwrap.dedent(f"""
        import signal, sys, time
        sys.path.insert(0, {ROOT!r})
        from tornet import tornet as tn
        signal.signal(signal.SIGTERM, tn.signal_handler)
        tn.write_pidfile()
        print("ready", flush=True)
        time.sleep(60)
    """))
    env = dict(os.environ, XDG_RUNTIME_DIR=str(runtime_dir.parent))
    proc = subprocess.Popen([sys.executable, str(script)], env=env,
                            stdout=subprocess.PIPE, text=True)
    assert proc.stdout.readline().strip() == "ready"
    return proc


def test_reused_pid_wrong_start_time_is_not_signalled(runtime, tmp_path, monkeypatch):
    proc = _spawn_fake_tornet(tmp_path, runtime)
    try:
        kills = []
        monkeypatch.setattr(tn.os, "kill", lambda *a: kills.append(a))
        path = runtime / f"loop-{proc.pid}.pid"
        path.write_text(f"{proc.pid} 1\n")  # wrong start time
        tn.stop_services()
        assert kills == []
        assert proc.poll() is None
    finally:
        monkeypatch.undo()  # os.kill was patched process-wide
        proc.kill()
        proc.wait()


def test_real_tornet_loop_is_stopped(runtime, tmp_path):
    proc = _spawn_fake_tornet(tmp_path, runtime)
    try:
        path = runtime / f"loop-{proc.pid}.pid"
        assert path.exists()
        tn.stop_services()
        assert proc.wait(timeout=10) == 128 + signal.SIGTERM
        assert not path.exists(), "loop should remove its own PID file"
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


# --- Races: a loop removes its own PID file while --stop is running -------

def test_pidfile_removed_after_listing(runtime, no_commands, monkeypatch):
    """The file is listed, then deleted before --stop looks at it."""
    runtime.mkdir(mode=0o700)
    real_listdir = os.listdir
    monkeypatch.setattr(tn.os, "listdir",
                        lambda d: real_listdir(d) + ["loop-424242.pid"])
    tn.stop_services()  # must not raise FileNotFoundError
    assert not [c for c in no_commands if c[0] == "kill"]


def test_pidfile_removed_before_reading(runtime, no_commands, monkeypatch):
    """The file passes lstat, then is deleted before it is opened."""
    path = write_fake_pidfile(runtime, 424242, 1)

    def vanishing_open(p, *args, **kwargs):
        if os.fspath(p) == str(path):
            os.unlink(path)
            raise FileNotFoundError(2, "No such file or directory", str(p))
        return open(p, *args, **kwargs)

    monkeypatch.setattr(tn, "open", vanishing_open, raising=False)
    tn.stop_services()  # must not raise FileNotFoundError
    assert not [c for c in no_commands if c[0] == "kill"]


def test_stale_pidfile_removed_concurrently(runtime, no_commands, monkeypatch):
    """A stale file is deleted by someone else just before --stop deletes it."""
    path = write_fake_pidfile(runtime, 2 ** 23, 1)
    real_unlink = os.unlink

    def racing_unlink(p, *args, **kwargs):
        if os.fspath(p) == str(path) and os.path.exists(path):
            real_unlink(p)  # the other party wins the race
        return real_unlink(p, *args, **kwargs)

    monkeypatch.setattr(tn.os, "unlink", racing_unlink)
    tn.stop_services()  # must not raise FileNotFoundError
    assert not path.exists()
