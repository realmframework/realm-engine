"""Adversarial & legitimate regression tests for P1 admin module policy gates & remote Ollama blocks."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient


def test_p1_admin_policy_disabled_modules_return_403_across_all_opt_in_routers(area_client: TestClient, tmp_path: Path) -> None:
    (tmp_path / "policy.json").write_text(
        json.dumps({"disabled_modules": [
            "channels_bridge", "ai_engineering", "programming", "browser_pilot",
            "seo_aeo_geo", "requirements_eng", "learning_craft",
        ]}),
        encoding="utf-8",
    )
    for method, path in (
        ("GET", "/api/channels"),
        ("GET", "/api/mcp-hub"),
        ("GET", "/api/a2a"),
        ("GET", "/api/skills"),
        ("GET", "/api/creator-packs/inventory"),
        ("GET", "/api/programming"),
        ("GET", "/api/programming/services"),
        ("GET", "/api/browser"),
        ("GET", "/api/seo"),
        ("GET", "/api/requirements"),
        ("GET", "/api/study/deck"),
        ("POST", "/api/export/slides"),
    ):
        res = area_client.request(method, path)
        assert res.status_code == 403, f"Expected 403 for disabled module route {method} {path}, got {res.status_code}"

    # Core Autonomy endpoint remains available even when Programming Studio is policy-disabled
    assert area_client.get("/api/autonomy").status_code == 200


def test_p1_remote_ollama_blocked_across_pull_verify_audio_and_diagnostics(area_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OLLAMA_HOST", "https://remote-ollama.example:11434")
    monkeypatch.delenv("REALM_ALLOW_REMOTE_OLLAMA", raising=False)
    assert area_client.post("/api/workspace", json={"strict_local_only": True}).status_code == 200

    assert area_client.post("/api/system/pull-model", json={"model": "embedding"}).status_code == 403
    assert area_client.post("/api/keys/verify", json={"provider": "ollama"}).status_code == 403

    net_calls: list[str] = []
    monkeypatch.setattr(httpx, "Client", lambda **_kw: net_calls.append("client") or None)
    st = area_client.get("/api/audio/status")
    assert st.status_code == 200 and st.json()["phonon_available"] is False
    diag = area_client.get("/api/diagnostics")
    assert diag.status_code == 200 and diag.json()["ollama_loaded_models"] == []
    assert net_calls == []
