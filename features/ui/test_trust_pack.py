"""Tests for Invisible Trust Pack: Admin Policy Lock, Custom Endpoint, Audit Log & Full Backups."""

from __future__ import annotations

import io
import json
import os
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import audit_log, custom_endpoint
from core.ai_stream import is_local_policy_satisfied
from core.contracts import WorkspaceConfig
from features.ui import app as ui_app


def _client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.delenv("REALM_POLICY_PATH", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(ui_app.workspace, "WORKSPACE_FILE", tmp_path / "workspace.json")
    (tmp_path / "knowledge_base").mkdir(parents=True, exist_ok=True)
    (tmp_path / "knowledge_base" / "seed.md").write_text("# Seed\n\nHello.\n", encoding="utf-8")
    ui_app._set_workspace_config(ui_app.workspace.load_workspace_config())
    return TestClient(ui_app._build_local_app())


def test_admin_policy_invisible_by_default_and_enforced_when_present(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(tmp_path, monkeypatch)
    # Without policy.json -> inactive (zero UI impact)
    assert client.get("/api/workspace").json()["policy"]["active"] is False

    # Deploy read-only IT policy.json
    (tmp_path / "policy.json").write_text(json.dumps({
        "organization_name": "Acme GmbH",
        "enforce_local_only": True,
        "disabled_modules": ["health_vitality"],
        "max_autonomy_ceiling": "tier_1_2",
        "allowed_providers": ["builtin", "ollama", "custom"],
        "allow_custom_endpoint_under_local_lock": True,
        "custom_base_url": "https://llm.acme.internal/v1",
        "custom_model": "qwen2.5-coder",
    }), encoding="utf-8")
    ws = client.get("/api/workspace").json()
    assert ws["policy"]["active"] is True and ws["policy"]["organization_name"] == "Acme GmbH"

    # Attempting to disable Local-Only Lock -> 403 + logged to audit.jsonl
    cur = WorkspaceConfig.model_validate(ws["config"])
    bad_ws = client.post("/api/workspace", json=cur.model_copy(update={"strict_local_only": False}).model_dump())
    assert bad_ws.status_code == 403

    # Attempting to enable IT-disabled module -> 403 & policy_locked=True
    assert client.patch("/api/modules/health_vitality", json={"enabled": True}).status_code == 403
    mods = {m["id"]: m for m in client.get("/api/modules").json()["modules"]}
    assert mods["health_vitality"]["policy_locked"] is True and mods["health_vitality"]["enabled"] is False

    # Attempting to elevate Autonomy above policy cap -> 403
    pat = client.post("/api/autonomy/patch", json={"scope": "workspace", "new_ceiling": "tier_1_3_patched", "evidence": "Passed 20 runs cleanly"})
    assert pat.status_code == 403

    # Disallowed provider blocked -> 403
    assert client.get("/api/models?provider=openai").status_code == 403


def test_custom_endpoint_validation_and_local_lock_rules(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(tmp_path, monkeypatch)
    # Reject unsafe URL schemes & cloud IMDS metadata IP
    for bad in ("file:///etc/passwd", "http://169.254.169.254/latest", "http://user:pass@127.0.0.1:1234/v1"):
        with pytest.raises(ValueError):
            custom_endpoint.normalize_custom_base(bad)

    # Save loopback LM Studio URL -> works EVEN while strict_local_only=True
    r = client.post("/api/workspace/appearance", json={"custom_base_url": "http://127.0.0.1:1234/v1", "custom_model": "qwen-local"})
    assert r.status_code == 200
    assert custom_endpoint.custom_chat_url("http://127.0.0.1:1234/v1") == "http://127.0.0.1:1234/v1/chat/completions"
    assert is_local_policy_satisfied(WorkspaceConfig(strict_local_only=True, custom_base_url="http://127.0.0.1:1234/v1"), "custom")

    # Remote custom URL blocked under strict_local_only=True, allowed when unlocked
    assert not is_local_policy_satisfied(WorkspaceConfig(strict_local_only=True, custom_base_url="https://api.gateway.example/v1"), "custom")
    assert is_local_policy_satisfied(WorkspaceConfig(strict_local_only=False, custom_base_url="https://api.gateway.example/v1"), "custom")


def test_audit_log_secret_scrubbing_csv_safety_and_public_isolation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(tmp_path, monkeypatch)
    audit_log.record_audit_event(tmp_path, "ai_query", area="knowledge_base", provider="openai", model="gpt-4o", external_egress=True, detail="=CMD() key sk-1234567890abcdef1234567890abcdef")
    if os.name == "posix":
        assert ((tmp_path / "logs" / "audit.jsonl").stat().st_mode & 0o777) == 0o600
    j_res = client.get("/api/compliance/audit-log/export?fmt=jsonl")
    assert j_res.status_code == 200 and "sk-1234567890" not in j_res.text and "ai_query" in j_res.text
    c_res = client.get("/api/compliance/audit-log/export?fmt=csv")
    assert c_res.status_code == 200 and "'=CMD()" in c_res.text

    monkeypatch.setenv("REALM_MODE", "public")
    pub = TestClient(ui_app.build_public_app())
    assert pub.get("/api/compliance/audit-log").status_code == 404
    assert pub.get("/api/compliance/audit-log/export").status_code == 404


def test_full_workspace_backup_preserves_studios_and_meta_without_secrets_or_health(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client(tmp_path, monkeypatch)
    assert client.post("/api/requirements/items", json={"title": "Keep in backup", "statement": "System shall preserve REQ items in backup ZIP.", "priority": "must"}).status_code == 200
    (tmp_path / "memory").mkdir(parents=True, exist_ok=True)
    (tmp_path / "memory" / "USER.md").write_text("# User Profile\nPrefer concise replies.\n", encoding="utf-8")
    (tmp_path / "skills" / "review").mkdir(parents=True, exist_ok=True)
    (tmp_path / "skills" / "review" / "SKILL.md").write_text("---\nname: Review\n---\n# Protocol\n", encoding="utf-8")
    (tmp_path / "modules" / "health_vitality").mkdir(parents=True, exist_ok=True)
    (tmp_path / "modules" / "health_vitality" / "health.json").write_text('{"daily_logs":[{"date":"2026-11-23","weight":80.0}]}', encoding="utf-8")
    (tmp_path / "secrets.json").write_text('{"openai":"sk-topsecret"}', encoding="utf-8")
    (tmp_path / ".channels_secrets.json").write_text('{"webhook_token":"rlm_secret"}', encoding="utf-8")

    exp = client.get("/api/backup/export", headers={"X-Knowledge-Area": "knowledge_base"})
    assert exp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(exp.content)) as zf:
        names = set(zf.namelist())
    assert {"seed.md", "requirements.json", "realm_meta/memory/USER.md", "realm_meta/skills/review/SKILL.md"}.issubset(names)
    assert b"sk-topsecret" not in exp.content and b"rlm_secret" not in exp.content and b"80.0" not in exp.content
