"""Security & functional tests for opt-in Agent Harness sandbox driver (Docker / sbx)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from core import sandbox_driver as sd
from features.agent_harness import tools_exec


def test_build_sandbox_argv_enforces_hardened_docker_and_sbx_isolation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ws = tmp_path / "project"
    ws.mkdir()
    monkeypatch.setattr(sd.shutil, "which", lambda name: f"/usr/bin/{name}")

    d_argv = sd.build_sandbox_argv("docker", ws, ["pytest", "-q"], container_name="realm-sbx-abc123")
    assert d_argv[:5] == ["/usr/bin/docker", "run", "--rm", "--name", "realm-sbx-abc123"]
    for flag in ("--network=none", "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges", "--pids-limit=256", "--memory=1g", "--cpus=2"):
        assert flag in d_argv
    assert f"{ws.resolve()}:/workspace:rw" in d_argv and d_argv[-3:] == ["python:3.12-slim", "pytest", "-q"]
    assert "-e" not in d_argv

    s_argv = sd.build_sandbox_argv("sbx", ws, ["pytest", "-q"], container_name="realm-sbx-abc123")
    assert s_argv == ["/usr/bin/sbx", "run", "--network=none", "--workdir", str(ws.resolve()), "--", "pytest", "-q"]


def test_sandbox_rejects_root_home_symlinks_and_unsafe_images(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ws = tmp_path / "project"
    ws.mkdir()
    monkeypatch.setattr(sd.shutil, "which", lambda name: f"/usr/bin/{name}")

    with pytest.raises(ValueError, match="root or home"):
        sd.build_sandbox_argv("docker", Path.home(), ["ls"], container_name="realm-sbx-1")
    with pytest.raises(ValueError, match="root or home"):
        sd.build_sandbox_argv("docker", Path(ws.anchor), ["ls"], container_name="realm-sbx-1")
    with pytest.raises(ValueError, match="Invalid sandbox container image"):
        sd.build_sandbox_argv("docker", ws, ["ls"], container_name="realm-sbx-1", image="--privileged alpine")
    with pytest.raises(ValueError, match="Command argv"):
        sd.build_sandbox_argv("docker", ws, [], container_name="realm-sbx-1")


def test_sandbox_fails_closed_when_unavailable_and_cleans_up_on_timeout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ws = tmp_path / "project"
    ws.mkdir()

    # Fail closed — NEVER silently fall back to unsandboxed host execution!
    monkeypatch.setattr(sd, "detect_sandbox_drivers", lambda: {"available": False, "drivers": [], "default_driver": "", "sbx": False, "docker": False})
    host_ran: list[object] = []
    monkeypatch.setattr(tools_exec, "_run_argv", lambda *a, **k: host_ran.append(a) or (True, "HOST"))
    for mode in ("auto", "docker", "sbx"):
        ok, out, _ = tools_exec.tool_run_command(ws, "echo hi", sandbox_mode=mode)  # type: ignore[arg-type]
        assert ok is False and "sandbox mode" in out.lower() and host_ran == []

    # Timeout forcibly removes the container and clears active registry
    monkeypatch.setattr(sd, "detect_sandbox_drivers", lambda: {"available": True, "drivers": ["docker"], "default_driver": "docker", "sbx": False, "docker": True})
    monkeypatch.setattr(sd.shutil, "which", lambda name: f"/usr/bin/{name}")
    removed: list[str] = []
    monkeypatch.setattr(sd, "_force_remove_container", lambda name: removed.append(name))

    def _timeout(*_a: object, **_k: object) -> object:
        raise subprocess.TimeoutExpired(cmd=["docker"], timeout=5)

    monkeypatch.setattr(sd, "run_utf8", _timeout)
    ok_t, out_t = sd.run_in_sandbox("docker", ws, ["sleep", "99"], timeout=5.0)
    assert ok_t is False and "timed out" in out_t and len(removed) == 1 and removed[0].startswith("realm-sbx-")
    assert sd.cleanup_active_sandboxes() == 0

    # Legitimate sandboxed run through tool_run_command and tool_run_verification
    (ws / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    seen_cmds: list[list[str]] = []

    def _ok_run(cmd: list[str], **_k: object) -> SimpleNamespace:
        seen_cmds.append(cmd)
        return SimpleNamespace(returncode=0, stdout="sandbox ok", stderr="")

    monkeypatch.setattr(sd, "run_utf8", _ok_run)
    ok_c, out_c, _ = tools_exec.tool_run_command(ws, "python -V", sandbox_mode="docker")
    ok_v, out_v, _ = tools_exec.tool_run_verification(ws, "pytest", approved=True, sandbox_mode="auto")
    assert ok_c and "[sandbox:docker]" in out_c and "sandbox ok" in out_c
    assert ok_v and "[Pytest Suite]" in out_v and "[sandbox:docker]" in out_v
    assert len(seen_cmds) == 2 and all("--network=none" in c for c in seen_cmds)
