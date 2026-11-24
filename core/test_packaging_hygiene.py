"""Regression tests for Wave 4 packaging, signing, notarization, plist & CI contracts."""

from __future__ import annotations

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


def test_ci_and_release_workflows_cover_desktop_group_and_intel_mac() -> None:
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    rel = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "--group desktop" in ci and "macos-15-intel" in ci
    assert "--group desktop" in rel and "macos-15-intel" in rel
