"""Settings ownership and rail contracts complement native browser interaction checks."""

import re

from fastapi.testclient import TestClient


def test_settings_has_full_canvas_panels_with_one_copy_of_controls(area_client: TestClient) -> None:
    html = area_client.get("/").text
    settings = html.split('<dialog id="settings-modal"', 1)[1].split("</dialog>", 1)[0]
    tabs = ("workspace", "appearance", "desktop", "updates", "ai", "local-ai", "voice", "rag", "privacy", "backup")
    assert settings.count('role="tab"') == len(tabs) and settings.count('role="tabpanel"') == len(tabs)
    assert 'id="settings-search-input"' in settings and 'class="cfg-rail"' in settings
    for name in tabs:
        assert f'id="settings-tab-{name}"' in settings
        assert f'aria-labelledby="settings-tab-{name}"' in settings
    for hidden_tab in tabs[1:]:
        assert f'id="settings-panel-{hidden_tab}" role="tabpanel" aria-labelledby="settings-tab-{hidden_tab}" hidden' in settings
    for control in ("provider", "api-key", "tts-model", "tts-voice", "daily-cloud-request-limit", "download-backup-btn", "workspace-logo-input", "theme-accent-picker", "reset-all-settings-btn", "rag-top-k", "rag-rrf-k", "rag-temperature", "governance-local-only", "run-audit-btn", "scrub-vault-btn", "export-compliance-btn"):
        assert settings.count(f'id="{control}"') == 1
    assert 'id="settings-advanced"' not in html
    for control in ("update-check-btn", "settings-lai-panel"):
        assert settings.count(f'id="{control}"') == 1
    assert 'id="rag-studio-modal"' not in html and 'id="rag-modal"' not in html
    assert 'id="cfg-strict-local-only"' not in html


def test_sidebar_owns_workspace_popover_and_history_without_topics_or_audit(area_client: TestClient) -> None:
    html = area_client.get("/").text
    sidebar = html.split('<aside id="sidebar"', 1)[1].split("</aside>", 1)[0]
    assert 'popovertarget="workspace-menu"' in sidebar and 'id="workspace-menu" popover="auto"' in sidebar
    assert 'id="knowledge-areas"' in sidebar and 'id="new-area-btn"' in sidebar
    assert re.search(r'id="recent-chats-list"[^>]*flex-1[^>]*overflow-y-auto', sidebar)
    assert "Topics" not in sidebar and 'id="tags"' not in sidebar
    for removed in ("ui-mode-switch", "data-ui-mode-choice", "sidebar-compliance-btn", "rag-studio-btn", "how-rag-btn"):
        assert removed not in html
    assert "localStorage.getItem(\"ui_mode\")" not in html and "setUIMode" not in html
    assert "library-topics" in html and "data-library-tag" in html


def test_full_canvas_ux_clean_agents_basic_bottom_tools_and_graph_hud(area_client: TestClient) -> None:
    html = area_client.get("/").text
    for expected in (
        'id="bp-tab-terminal"',
        'id="bp-tab-library"',
        'id="bp-term-actions"',
        'id="term-stage"',
        "/static/xterm.js",
        "/static/xterm-addon-fit.js",
        "/static/xterm.css",
        'id="cp-options-btn"',
        'id="cp-workspace-tools-toggle"',
        "gh-scope-group",
        "gh-legend-bar",
        "CANVAS_SURFACE_RAIL_MAP",
        "bindWorkspaceSurfacesUX",
    ):
        assert expected in html, f"Missing expected marker: {expected}"
    assert 'id="cp-mode-chat"' not in html and 'id="cp-mode-agent"' not in html
    assert 'id="bp-tab-scratchpad"' not in html and 'id="bp-tab-output"' not in html
    assert 'id="term-input"' not in html
    assert 'escapeHtml(a.name + cls)' not in html
