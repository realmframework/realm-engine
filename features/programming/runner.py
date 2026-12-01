"""Safe auto-detected test, lint & typecheck runner presets (shell=False, zero injection)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from core import json_store as js
from core import runtime, subprocess_utils
from core.programming_contracts import PresetKind, RunnerPreset, RunRecord

_MAX_OUTPUT = 10_000


def _python_exe() -> str:
    if runtime.is_frozen():
        return shutil.which("python3") or shutil.which("python") or "python3"
    return sys.executable


def detect_presets(cwd: Path) -> list[RunnerPreset]:
    """Detect safe local verification presets from project manifest files."""
    presets: list[RunnerPreset] = []
    if not cwd.is_dir():
        return presets

    if (cwd / "pyproject.toml").is_file():
        uv = shutil.which("uv")
        prefix = ["uv", "run"] if uv else [_python_exe(), "-m"]
        presets.append(RunnerPreset(id="py_pytest", name="Python Tests (pytest)", command=[*prefix, "pytest", "-q"], display=" ".join([*prefix, "pytest", "-q"]), kind="test", tier="tier_3"))
        if uv or shutil.which("ruff"):
            cmd = ["uv", "run", "ruff", "check", "."] if uv else ["ruff", "check", "."]
            presets.append(RunnerPreset(id="py_ruff", name="Python Lint (ruff)", command=cmd, display=" ".join(cmd), kind="lint", tier="tier_3"))
        if uv or shutil.which("pyright"):
            cmd = ["uv", "run", "pyright"] if uv else ["pyright"]
            presets.append(RunnerPreset(id="py_pyright", name="Type Check (pyright)", command=cmd, display=" ".join(cmd), kind="typecheck", tier="tier_3"))

    pkg = cwd / "package.json"
    if pkg.is_file() and not pkg.is_symlink():
        try:
            scripts = json.loads(pkg.read_text(encoding="utf-8")).get("scripts", {})
        except (OSError, ValueError):
            scripts = {}
        if isinstance(scripts, dict):
            npm_targets: tuple[tuple[str, PresetKind], ...] = (("test", "test"), ("lint", "lint"), ("build", "build"))
            for name, kind in npm_targets:
                if name in scripts:
                    presets.append(RunnerPreset(id=f"npm_{name}", name=f"Node {name.title()} (npm)", command=["npm", "run", name], display=f"npm run {name}", kind=kind, tier="tier_3"))

    if (cwd / "Cargo.toml").is_file():
        presets.append(RunnerPreset(id="cargo_test", name="Rust Tests (cargo test)", command=["cargo", "test"], display="cargo test", kind="test", tier="tier_3"))
    if (cwd / "go.mod").is_file():
        presets.append(RunnerPreset(id="go_test", name="Go Tests (go test ./...)", command=["go", "test", "./..."], display="go test ./...", kind="test", tier="tier_3"))

    if not presets:
        presets.append(RunnerPreset(id="env_check", name="Verify Python Runtime", command=[_python_exe(), "--version"], display="python --version", kind="build", tier="tier_1"))
    return presets


def execute_preset(cwd: Path, preset: RunnerPreset, *, approved_by_player: bool = False, timeout: float = 45.0) -> RunRecord:
    """Execute a verified preset argv safely with shell=False and bounded output."""
    t0 = time.monotonic()
    try:
        proc = subprocess_utils.run_utf8(preset.command, cwd=cwd, env=subprocess_utils.sanitized_subprocess_env(), timeout=timeout, check=False)
        exit_code = proc.returncode
        combined = ((proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")).strip()
    except subprocess.TimeoutExpired:
        exit_code, combined = 124, f"Command timed out after {int(timeout)}s."
    except OSError as exc:
        exit_code, combined = 127, f"Could not launch executable: {exc}"
    dur_ms = int((time.monotonic() - t0) * 1000)
    tail = combined[-_MAX_OUTPUT:] if len(combined) > _MAX_OUTPUT else combined
    return RunRecord(
        id=js.new_id("run"), preset_id=preset.id, command_display=preset.display, tier=preset.tier,
        exit_code=exit_code, duration_ms=dur_ms, output_tail=tail, ran_at=js.utc_now(),
        approved_by_player=approved_by_player,
    )
