"""Adversarial & legitimate regression tests for Batch 1 P0 UI, Backup & Public Snapshot defenses."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from core.contracts import KnowledgeChunk
from features.ui import (
    backup_state,
    inspector_copilot_script,
    public_config,
    studio_script,
)


def test_p0_inspector_telemetry_xss_is_sanitized_on_restore_and_escaped_in_ui(area_client: TestClient) -> None:
    xss = "<img src=x onerror=alert(1)>"
    sanitized = backup_state.sanitize_telemetry({
        "prompt_tokens": xss,
        "completion_tokens": 42,
        "tokens_per_sec": "<svg onload=alert(1)>",
        "duration_ms": 1250.5,
        "cache_read_tokens": True,
        "model": f"gpt-5{xss}",
        "injected": {"evil": 1},
    })
    assert "prompt_tokens" not in sanitized and "tokens_per_sec" not in sanitized and "cache_read_tokens" not in sanitized
    assert sanitized["completion_tokens"] == 42 and sanitized["duration_ms"] == 1250.5
    assert "<" not in str(sanitized["model"]) and "injected" not in sanitized

    buf = io.BytesIO()
    chats = [{
        "chat_id": "chat_xss_1", "title": "Imported", "updated_at": "2026-11-30T10:00:00Z", "area": "knowledge_base", "active_dirs": ["knowledge_base"],
        "turns": [{"query": "hi", "created_at": "2026-11-30T10:00:00Z", "telemetry": {"prompt_tokens": xss, "completion_tokens": 11, "tokens_per_sec": xss, "model": "qwen3"}}],
    }]
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("chats.json", json.dumps(chats))
        zf.writestr("safe.md", "# Safe\n\n## Intro\nHello\n")
    res = area_client.post("/api/backup/import", files={"file": ("xss.zip", buf.getvalue(), "application/zip")})
    assert res.status_code == 200
    hit = area_client.get("/api/chats/chat_xss_1").json()
    tel = hit["turns"][0]["telemetry"]
    assert "prompt_tokens" not in tel and "tokens_per_sec" not in tel and tel["completion_tokens"] == 11

    assert "Number.isFinite(Number(v))" in studio_script.STUDIO_SCRIPT and "escapeHtml(spd)" in studio_script.STUDIO_SCRIPT
    assert "Number.isFinite(Number(v))" in inspector_copilot_script.INSPECTOR_COPILOT_SCRIPT and "escapeHtml(pTok)" in inspector_copilot_script.INSPECTOR_COPILOT_SCRIPT


def test_p0_backup_honors_exclusions_blocks_credentials_and_unions_restore_exclusions(area_client: TestClient, tmp_path: Path) -> None:
    kb = tmp_path / "knowledge_base"
    (kb / "private").mkdir(parents=True, exist_ok=True)
    (kb / "private" / "payroll.md").write_text("# Payroll\nSecret salary data\n", encoding="utf-8")
    (kb / "public_note.md").write_text("# Public\nSafe guide\n", encoding="utf-8")
    (kb / "login_vault.json").write_text('{"entries":[{"origin":"https://x.com","password":"pw"}]}', encoding="utf-8")
    (kb / "leak.py").write_text("KEY = '-----BEGIN RSA PRIVATE KEY-----\\nabc\\n-----END RSA PRIVATE KEY-----'\n", encoding="utf-8")

    assert area_client.post("/api/workspace", json={"excluded_subfolders": {"knowledge_base": ["private"]}}).status_code == 200
    exp = area_client.get("/api/backup/export")
    assert exp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(exp.content)) as zf:
        names = set(zf.namelist())
    assert "public_note.md" in names
    assert not any(n.startswith("private/") for n in names)
    assert "login_vault.json" not in names and "leak.py" not in names

    # Restore rejects credential files inside backup archive
    bad_zip = io.BytesIO()
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("notes.md", "# Key\n-----BEGIN OPENSSH PRIVATE KEY-----\nabc\n-----END OPENSSH PRIVATE KEY-----\n")
    assert area_client.post("/api/backup/import", files={"file": ("cred.zip", bad_zip.getvalue(), "application/zip")}).status_code == 400

    # Restore into fresh area with empty exclusions preserves incoming excluded_subfolders (union)
    assert area_client.post("/api/workspace", json={"excluded_subfolders": {}}).status_code == 200
    union_zip = io.BytesIO()
    with zipfile.ZipFile(union_zip, "w") as zf:
        zf.writestr("workspace.json", json.dumps({"knowledge_dir": "knowledge_base", "active_dirs": ["knowledge_base"], "excluded_subfolders": {"knowledge_base": ["hr/private"]}}))
        zf.writestr("fresh_note.md", "# Fresh\n\n## Intro\nHello\n")
    res = area_client.post("/api/backup/import", files={"file": ("union.zip", union_zip.getvalue(), "application/zip")})
    assert res.status_code == 200
    assert res.json()["config"]["excluded_subfolders"]["knowledge_base"] == ["hr/private"]


def test_p0_public_snapshot_filters_secret_stems_and_credential_chunks(tmp_path: Path) -> None:
    vault = tmp_path / "guides"
    vault.mkdir()

    def fake_ingest(_dir: Path) -> list[KnowledgeChunk]:
        return [
            KnowledgeChunk(id="c1", doc_id="safe_guide", title="Safe", file_path="safe_guide.md", tags=[], content="Public docs."),
            KnowledgeChunk(id="c2", doc_id="secrets__json", title="Secrets", file_path="secrets.json", tags=[], content='{"openai":"sk-123"}'),
            KnowledgeChunk(id="c3", doc_id="login_vault__json", title="Vault", file_path="login_vault.json", tags=[], content="entries"),
            KnowledgeChunk(id="c4", doc_id="innocent", title="Note", file_path="innocent.md", tags=[], content="-----BEGIN PRIVATE KEY-----\nxyz"),
        ]

    _areas, chunks = public_config.load_public_snapshot(tmp_path, ["guides"], "/knowledge/{area}/{doc_id}", fake_ingest)
    assert [c.doc_id for c in chunks] == ["safe_guide"]
