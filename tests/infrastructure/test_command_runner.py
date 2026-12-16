import subprocess
from types import SimpleNamespace

import pytest

from net_info.infrastructure.command_runner import CommandError, SubprocessRunner


def test_success_returns_stdout(monkeypatch):
    captured = {}

    def fake_run(args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return SimpleNamespace(returncode=0, stdout="hello\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = SubprocessRunner().run(("echo", "hello"), timeout=3.0)
    assert result == "hello\n"
    assert captured["args"] == ["echo", "hello"]
    assert captured["kwargs"]["timeout"] == 3.0
    assert captured["kwargs"]["check"] is False


def test_nonzero_with_stderr_detail(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(returncode=2, stdout="", stderr="bad thing\n"),
    )
    with pytest.raises(CommandError, match="exited with status 2: bad thing"):
        SubprocessRunner().run(["cmd"])


def test_nonzero_with_stdout_detail(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(returncode=1, stdout="out", stderr=""),
    )
    with pytest.raises(CommandError, match="status 1: out"):
        SubprocessRunner().run(["cmd"])


def test_nonzero_without_detail(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(returncode=1, stdout="", stderr=""),
    )
    with pytest.raises(CommandError) as error:
        SubprocessRunner().run(["cmd"])
    assert str(error.value) == "cmd exited with status 1"


def test_oserror_is_wrapped(monkeypatch):
    def fake_run(*args, **kwargs):
        raise OSError("missing binary")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(CommandError, match="missing binary"):
        SubprocessRunner().run(["cmd"])


def test_timeout_is_wrapped(monkeypatch):
    def fake_run(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="cmd", timeout=1)

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(CommandError):
        SubprocessRunner().run(["cmd"], timeout=1)
