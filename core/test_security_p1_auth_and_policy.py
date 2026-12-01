"""Adversarial & legitimate regression tests for Batch 2 P1 auth, policy lock & Windows signing."""

from __future__ import annotations

import json
import re
from pathlib import Path

import httpx
import pytest
from fastapi import HTTPException
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from core import (
    ai_stream,
    companion_transport,
    context_meter,
    decision_models,
    desktop_access,
    desktop_support,
    http_guard,
)
from core.contracts import WorkspaceConfig


def test_p1_companion_url_rejects_loopback_and_desktop_proxy_pins_companion_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    for bad in ("https://127.0.0.1:8443", "https://localhost:8443", "https://[::1]:8443"):
        monkeypatch.setenv("REALM_COMPANION_PUBLIC_URL", bad)
        assert companion_transport.configured_public_url() == ""
    monkeypatch.setenv("REALM_COMPANION_PUBLIC_URL", "https://realm.tailnet.ts.net")
    assert companion_transport.configured_public_url() == "https://realm.tailnet.ts.net"

    seen: list[bool] = []

    async def handler(request: Request) -> JSONResponse:
        seen.append(bool(request.scope.get("realm_companion_listener")))
        return JSONResponse({"ok": True})

    protected, _, _ = desktop_access.protect_desktop(Starlette(routes=[Route("/api/memory", handler)]), 8123)
    client = TestClient(protected, base_url="http://127.0.0.1:8123")
    res = client.get("/api/memory", headers={"Host": "realm.tailnet.ts.net"})
    assert res.status_code == 200 and seen == [True]


def test_p1_http_guard_blocks_same_site_cross_port_api_requests() -> None:
    scope = {"type": "http", "method": "GET", "path": "/api/workspace", "client": ("127.0.0.1", 55555), "headers": [(b"host", b"127.0.0.1:8000"), (b"sec-fetch-site", b"same-site")]}
    headers, dup = http_guard.collect_headers(scope)
    blocked = http_guard.validate_local_request(scope, headers, dup)
    assert blocked is not None and blocked[0] == 403

    ok_scope = {**scope, "headers": [(b"host", b"127.0.0.1:8000"), (b"sec-fetch-site", b"same-origin")]}
    ok_headers, ok_dup = http_guard.collect_headers(ok_scope)
    assert http_guard.validate_local_request(ok_scope, ok_headers, ok_dup) is None


def test_p1_admin_policy_enforce_local_only_and_remote_ollama_guards(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    (tmp_path / "policy.json").write_text(json.dumps({"enforce_local_only": True}), encoding="utf-8")
    unlocked_cfg = WorkspaceConfig(strict_local_only=False)
    assert ai_stream.is_local_policy_satisfied(unlocked_cfg, "openai", "gpt-4o-mini") is False
    with pytest.raises(HTTPException) as exc:
        ai_stream.require_local_policy(unlocked_cfg, "openai", "gpt-4o-mini")
    assert exc.value.status_code == 403

    monkeypatch.setenv("OLLAMA_HOST", "https://remote-ollama.example")
    monkeypatch.delenv("REALM_ALLOW_REMOTE_OLLAMA", raising=False)
    monkeypatch.setattr(ai_stream, "list_installed_builtin_models", lambda: [])
    with pytest.raises(PermissionError):
        ai_stream.resolve_background_provider(WorkspaceConfig(strict_local_only=True))

    called: list[str] = []
    monkeypatch.setattr(httpx, "Client", lambda **_kw: called.append("net") or None)
    assert decision_models.discover_ollama_decision_models(strict_local_only=True, root=tmp_path) == []
    context_meter._CTX_CACHE.clear()
    assert context_meter.model_context_window("ollama", "qwen3:8b") == 32_768
    assert called == []


def test_p1_windows_signing_regex_and_browser_fallback_lifecycle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    script = Path("packaging/windows_signing.ps1").read_text(encoding="utf-8")
    assert r"^[A-Za-z]:\\[A-Za-z0-9_(). \\-]+\\signtool\.exe$" in script
    pat = re.compile(r"^[A-Za-z]:\\[A-Za-z0-9_(). \\-]+\\signtool\.exe$", re.IGNORECASE)
    assert pat.fullmatch(r"C:\Program Files (x86)\Windows Kits\10\bin\10.0.22621.0\x64\signtool.exe")
    assert not pat.fullmatch(r"C:\evil\cmd.exe")
    assert not pat.fullmatch(r'C:\foo" & calc.exe\signtool.exe')

    shown: list[str] = []
    opened: list[str] = []
    monkeypatch.setattr(desktop_support, "is_frozen", lambda: True)
    monkeypatch.setattr(desktop_support.sys, "platform", "win32")
    monkeypatch.setattr(desktop_support, "show_native_error", lambda title, _msg: shown.append(title))
    monkeypatch.setattr(desktop_support.webbrowser, "open", lambda url, **_kw: opened.append(url) or True)
    import main as launcher
    monkeypatch.setattr(launcher, "find_app_browser", lambda: None)
    desktop_support.run_browser_fallback("http://127.0.0.1:8123/_realm_desktop_access#k")
    assert opened and shown and "Browser Mode" in shown[0]
