"""Strictly opt-in sandbox driver (Docker / sbx) for Agent Harness command & verification execution."""

from __future__ import annotations

import re
import shutil
import subprocess
import threading
import uuid
from contextlib import suppress
from pathlib import Path
from typing import Literal

from core.subprocess_utils import run_utf8, sanitized_subprocess_env

SandboxMode = Literal["off", "auto", "docker", "sbx"]
SandboxDriver = Literal["docker", "sbx"]

DEFAULT_SANDBOX_IMAGE = "python:3.12-slim"
_IMAGE_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._/:@-]{0,127}$")
_LOCK = threading.Lock()
_ACTIVE_CONTAINERS: set[str] = set()


def _probe_binary(name: str, check_args: list[str]) -> str:
    binary = shutil.which(name)
    if not binary:
        return ""
    try:
        proc = run_utf8([binary, *check_args], timeout=2.5, env=sanitized_subprocess_env(), check=False)
        return binary if proc.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def detect_sandbox_drivers() -> dict[str, object]:
    """Detect available local sandbox drivers without starting daemons or requiring installs."""
    sbx_bin = _probe_binary("sbx", ["--version"])
    docker_bin = _probe_binary("docker", ["info", "--format", "{{.ServerVersion}}"])
    drivers = [name for name, path in (("sbx", sbx_bin), ("docker", docker_bin)) if path]
    return {"available": bool(drivers), "drivers": drivers, "default_driver": drivers[0] if drivers else "", "sbx": bool(sbx_bin), "docker": bool(docker_bin)}

def resolve_driver(mode: SandboxMode) -> tuple[SandboxDriver | None, str]:
    """Resolve requested sandbox mode; fail closed if opted-in driver is unavailable."""
    if mode == "off":
        return None, ""
    info = detect_sandbox_drivers()
    if mode == "auto":
        if info["sbx"]:
            return "sbx", ""
        return ("docker", "") if info["docker"] else (None, "Sandbox mode 'auto' was requested, but neither 'sbx' nor a running Docker daemon was found.")
    if mode == "sbx":
        return ("sbx", "") if info["sbx"] else (None, "Sandbox mode 'sbx' was requested, but 'sbx' is not installed or available.")
    return ("docker", "") if info["docker"] else (None, "Sandbox mode 'docker' was requested, but Docker is not installed or running.")

def _validate_workspace_mount(cwd: Path) -> Path:
    if cwd.is_symlink() or not cwd.is_dir():
        raise ValueError("Sandbox workspace must be an existing non-symlink directory.")
    resolved = cwd.resolve()
    if resolved == resolved.parent or resolved == Path.home().resolve():
        raise ValueError("Refusing to mount filesystem root or home directory into a sandbox.")
    return resolved

def build_sandbox_argv(
    driver: SandboxDriver, cwd: Path, argv: list[str], *, container_name: str, image: str = DEFAULT_SANDBOX_IMAGE,
) -> list[str]:
    """Build hardened default-deny egress argv for Docker or sbx without host secret leaks."""
    if not argv:
        raise ValueError("Command argv cannot be empty.")
    resolved = _validate_workspace_mount(cwd)
    if driver == "sbx":
        sbx_bin = shutil.which("sbx") or "sbx"
        return [sbx_bin, "run", "--network=none", "--workdir", str(resolved), "--", *argv]
    clean_img = (image or DEFAULT_SANDBOX_IMAGE).strip()
    if not _IMAGE_RE.fullmatch(clean_img) or clean_img.startswith("-"):
        raise ValueError("Invalid sandbox container image name.")
    docker_bin = shutil.which("docker") or "docker"
    return [
        docker_bin, "run", "--rm", "--name", container_name,
        "--network=none", "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--pids-limit=256", "--memory=1g", "--cpus=2",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=128m",
        "-v", f"{resolved}:/workspace:rw", "-w", "/workspace",
        clean_img, *argv,
    ]


def _force_remove_container(container_name: str) -> None:
    if not (docker_bin := shutil.which("docker")):
        return
    with suppress(OSError, subprocess.SubprocessError):
        run_utf8([docker_bin, "rm", "-f", container_name], timeout=5.0, env=sanitized_subprocess_env(), check=False)


def cleanup_active_sandboxes() -> int:
    """Force-stop and remove any running REALM sandbox containers on app shutdown."""
    with _LOCK:
        names = list(_ACTIVE_CONTAINERS)
        _ACTIVE_CONTAINERS.clear()
    for name in names:
        _force_remove_container(name)
    return len(names)


def run_in_sandbox(
    mode: SandboxMode,
    cwd: Path,
    argv: list[str],
    *,
    timeout: float = 45.0,
    image: str = DEFAULT_SANDBOX_IMAGE,
) -> tuple[bool, str]:
    """Execute argv inside the selected default-deny sandbox with guaranteed teardown."""
    driver, err = resolve_driver(mode)
    if driver is None:
        return False, err or "Sandbox mode is disabled."
    cname = f"realm-sbx-{uuid.uuid4().hex[:12]}"
    try:
        cmd = build_sandbox_argv(driver, cwd, argv, container_name=cname, image=image)
    except ValueError as exc:
        return False, str(exc)
    if driver == "docker":
        with _LOCK:
            _ACTIVE_CONTAINERS.add(cname)
    try:
        proc = run_utf8(cmd, cwd=cwd, timeout=timeout, env=sanitized_subprocess_env(), check=False)
        out = "\n".join(p for p in (proc.stdout.strip(), proc.stderr.strip()) if p) or "(no output)"
        return proc.returncode == 0, f"[sandbox:{driver}] Exit code {proc.returncode}\n{out}"
    except subprocess.TimeoutExpired:
        if driver == "docker":
            _force_remove_container(cname)
        return False, f"[sandbox:{driver}] Command timed out after {int(timeout)}s (container terminated)."
    except (FileNotFoundError, OSError) as exc:
        return False, f"[sandbox:{driver}] Could not run sandbox: {exc}"
    finally:
        if driver == "docker":
            with _LOCK:
                _ACTIVE_CONTAINERS.discard(cname)
