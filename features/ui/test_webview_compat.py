"""Cross-WebView compatibility regressions (macOS 13/14 WKWebView, WebView2 119-137, WebKitGTK)."""

from __future__ import annotations

from pathlib import Path

from features.ui.ambient_script import AMBIENT_SCRIPT
from features.ui.backup_script import BACKUP_SCRIPT
from features.ui.companion_template import COMPANION_HTML
from features.ui.compliance_script import COMPLIANCE_SCRIPT
from features.ui.everyday_script import EVERYDAY_SCRIPT
from features.ui.forge_creator_script import FORGE_CREATOR_SCRIPT
from features.ui.form_styles import FORM_STYLES_CSS
from features.ui.shared_ui_script import SHARED_UI_SCRIPT
from features.ui.shell_styles import SHELL_STYLES_CSS
from features.ui.surface_styles import SURFACE_STYLES_CSS
from features.ui.template import HTML_PAGE
from features.ui.terminal_script import TERMINAL_SCRIPT
from features.ui.terminal_styles import TERMINAL_STYLES_CSS
from features.ui.theme_overrides import THEME_OVERRIDES_CSS
from features.ui.theme_script import THEME_SCRIPT
from features.ui.theme_styles import THEME_BRIDGE_CSS


def test_popover_api_is_guarded_across_all_ui_scripts() -> None:
    ui_dir = Path(__file__).parent
    for py_file in sorted(ui_dir.glob("*_script.py")):
        if py_file.name == "shared_ui_script.py":
            continue
        txt = py_file.read_text(encoding="utf-8")
        assert ':popover-open' not in txt, f"Unguarded :popover-open in {py_file.name}"
        assert ".showPopover()" not in txt, f"Unguarded .showPopover() in {py_file.name}"
        assert ".hidePopover()" not in txt, f"Unguarded .hidePopover() in {py_file.name}"
    assert "HAS_NATIVE_POPOVER" in SHARED_UI_SCRIPT
    assert "no-popover-api" in HTML_PAGE and "no-popover-api" in SHELL_STYLES_CSS


def test_chromium_119_to_137_sign_and_light_dark_fallbacks() -> None:
    assert "calc(sign(1))" in THEME_BRIDGE_CSS and "calc(sign(1))" in THEME_SCRIPT
    assert '@supports not (color: light-dark(white, black))' in THEME_OVERRIDES_CSS
    assert ':root[data-theme="dark"]' in TERMINAL_STYLES_CSS
    assert "bg.toLowerCase() === fg.toLowerCase()" in TERMINAL_SCRIPT
    assert "background: #64748B;" in FORM_STYLES_CSS
    assert "-webkit-backdrop-filter: none !important;" in SURFACE_STYLES_CSS


def test_media_downloads_and_clipboard_cross_engine_resilience() -> None:
    assert 'dictation.webm' not in EVERYDAY_SCRIPT and 'mime.includes("mp4")' in EVERYDAY_SCRIPT
    assert 'ambientAudioCtx.state !== "running"' in AMBIENT_SCRIPT
    assert "60000" in SHARED_UI_SCRIPT
    for mod_src in (BACKUP_SCRIPT, COMPLIANCE_SCRIPT, FORGE_CREATOR_SCRIPT):
        assert "downloadBlob(" in mod_src and "URL.revokeObjectURL" not in mod_src
    assert 'execCommand("copy")' in SHARED_UI_SCRIPT and 'execCommand("copy")' in COMPANION_HTML
