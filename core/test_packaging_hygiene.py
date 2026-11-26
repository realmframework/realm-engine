"""Regression tests for Wave 4 packaging, signing, notarization, plist & CI contracts."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_macos_spec_includes_permissions_and_quartz_hiddenimport() -> None:
    spec = (ROOT / "packaging" / "realm-engine.spec").read_text(encoding="utf-8")
    assert "NSLocalNetworkUsageDescription" in spec
    assert "NSSpeechRecognitionUsageDescription" in spec
    assert "NSMicrophoneUsageDescription" in spec
    assert '"Quartz"' in spec


def test_build_macos_script_syntax_sha1_auto_sign_and_inner_app_staple() -> None:
    script_path = ROOT / "packaging" / "build_macos.sh"
    if shutil.which("bash"):
        res = subprocess.run(["bash", "-n", str(script_path)], capture_output=True, text=True, check=False)
        assert res.returncode == 0, res.stderr
    src = script_path.read_text(encoding="utf-8")
    assert "([0-9A-Fa-f]{40})" in src
    assert 'xcrun stapler staple "$APP_BUNDLE"' in src
    assert 'xcrun stapler validate "$APP_BUNDLE"' in src


def test_windows_inno_setup_mutex_and_autostart_uninstall_cleanup() -> None:
    iss = (ROOT / "packaging" / "realm-engine.iss").read_text(encoding="utf-8")
    assert "AppMutex=REALMEngineSingleInstanceMutex" in iss
    assert "Flags: uninsdeletevalue" in iss


def test_workflows_use_supported_runners_and_read_only_pinned_actions() -> None:
    for path in sorted((ROOT / ".github" / "workflows").glob("*.y*ml")):
        source = path.read_text(encoding="utf-8")
        grants = re.findall(r"(?m)^[ \t]*permissions:[^\n]*\n(?:[ \t]+[^\n]*\n)*", source)
        assert grants == ["permissions:\n  contents: read\n"], path
        assert "secrets." not in source, path
        for runner in re.findall(r"(?m)^[ \t]*runs-on:[ \t]*(.+)$", source):
            assert runner in {"ubuntu-latest", "windows-latest"}, (path, runner)
        for action in re.findall(r"(?m)^\s*(?:- )?uses:\s*([^\s#]+)", source):
            assert re.fullmatch(r"[\w./-]+@[a-f0-9]{40}", action), (path, action)
        assert source.count("actions/checkout@") == source.count("persist-credentials: false"), path


def test_windows_candidate_workflow_requires_manual_dispatch_and_only_stages() -> None:
    workflows = ROOT / ".github" / "workflows"
    ci = (workflows / "ci.yml").read_text(encoding="utf-8")
    release = (workflows / "release.yml").read_text(encoding="utf-8")
    assert "--group desktop" in ci and "--group desktop" in release
    assert re.search(r"(?m)^on: workflow_dispatch\n\n\S", release)
    assert "runs-on: windows-latest" in release
    assert "./packaging/build_windows.ps1 -RequireInstaller" in release
    assert "actions/upload-artifact@" in release and "windows-test-only-x64-" in release
