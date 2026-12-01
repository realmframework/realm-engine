"""Tests for declarative .realm-pack.zip Blueprint Packs export, inspection, import & ZIP security guards."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import agent_personas, skills_store
from core.agentic_contracts import SkillSpec
from core.json_store import area_store_path
from core.module_state import is_module_enabled
from features.creator_packs import router as packs_router


def _client(root: Path, area: str = "knowledge_base") -> TestClient:
    app = FastAPI()
    app.include_router(packs_router.build_router(lambda: root, lambda: area))
    return TestClient(app)


def _zip_from_entries(entries: dict[str, str], *, symlink_entry: str | None = None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, text in entries.items():
            info = zipfile.ZipInfo(name)
            if symlink_entry and name == symlink_entry:
                info.external_attr = 0o120777 << 16
            zf.writestr(info, text)
    return buf.getvalue()


def test_export_inspect_and_roundtrip_import_preserves_privacy(tmp_path: Path) -> None:
    src_root, dst_root = tmp_path / "src", tmp_path / "dst"
    src_root.mkdir()
    dst_root.mkdir()

    # Seed private secrets & Living Memory that MUST NEVER be exported
    (src_root / "secrets.json").write_text('{"openai": "sk-secret-do-not-export"}', encoding="utf-8")
    (src_root / "memory").mkdir()
    (src_root / "memory" / "USER.md").write_text("# Private Health Info", encoding="utf-8")

    # Seed declarative agent, skill & workflow (with private run history stripped on export)
    agent_personas.save_agent(src_root, agent_id="ops_lead", name="Ops Lead", role="Ops", realm_class="warrior", instructions="Verify builds.")
    skills_store.write_skill(src_root, SkillSpec(slug="release-gate", name="Release Gate", description="Verify tests.", triggers=["release"], body="# Steps\n1. Run pytest."))
    wf_path = area_store_path("knowledge_base", "workflows.json", src_root)
    wf_path.parent.mkdir(parents=True, exist_ok=True)
    wf_path.write_text(json.dumps({
        "workflows": [{"id": "wf_ship", "name": "Ship Check", "description": "Check repo", "created_at": "2026-01-01T00:00:00Z", "updated_at": "2026-01-01T00:00:00Z", "nodes": [{"id": "n1", "kind": "trigger", "label": "Start"}], "edges": []}],
        "runs": [{"run_id": "run_private", "workflow_id": "wf_ship", "workflow_name": "Ship Check", "status": "completed", "started_at": "2026-01-01T00:00:00Z", "finished_at": "2026-01-01T00:00:01Z", "steps": []}],
    }), encoding="utf-8")

    src_client = _client(src_root)
    inv = src_client.get("/api/creator-packs/inventory").json()
    assert any(s["slug"] == "release-gate" for s in inv["skills"])
    assert any(w["id"] == "wf_ship" for w in inv["workflows"])

    exp = src_client.post("/api/creator-packs/export", json={
        "name": "Solopreneur Starter", "description": "Clean ops setup", "author": "Luis",
        "modules": ["ai_engineering", "workflows"], "agent_ids": ["ops_lead"], "skill_slugs": ["release-gate"], "workflow_ids": ["wf_ship"],
    })
    assert exp.status_code == 200 and exp.headers["content-type"] == "application/zip"
    raw_zip = exp.content

    with zipfile.ZipFile(io.BytesIO(raw_zip), "r") as zf:
        names = set(zf.namelist())
        assert names == {"pack.json", "agents/ops_lead/persona.md", "skills/release-gate/SKILL.md", "workflows.json"}
        assert "sk-secret" not in raw_zip.decode("latin1")
        assert "Private Health Info" not in raw_zip.decode("latin1")
        assert "run_private" not in zf.read("workflows.json").decode("utf-8")

    # Inspect in clean destination workspace MUST NOT mutate disk
    dst_client = _client(dst_root)
    insp = dst_client.post("/api/creator-packs/inspect", files={"file": ("solopreneur.realm-pack.zip", raw_zip, "application/zip")})
    assert insp.status_code == 200
    assert insp.json()["manifest"]["name"] == "Solopreneur Starter"
    assert not (dst_root / "skills").exists()

    # Suggested studios are visible in preview and remain off after a fresh import.
    assert set(insp.json()["modules"]) == {"ai_engineering", "workflows"}
    imp = dst_client.post("/api/creator-packs/import", files={"file": ("solopreneur.realm-pack.zip", raw_zip, "application/zip")})
    assert imp.status_code == 200
    counts = imp.json()["imported"]
    assert counts["agents"] == 1 and counts["skills"] == 1 and counts["workflows"] == 1
    assert counts["modules"] == []
    assert (dst_root / "skills" / "release-gate" / "SKILL.md").is_file()
    assert (dst_root / "agents" / "ops_lead" / "persona.md").is_file()
    assert (dst_root / "modules.json").is_file()
    assert not is_module_enabled(dst_root, "ai_engineering")
    assert not is_module_enabled(dst_root, "workflows")

    # Re-importing deduplicates workflows cleanly (0 new workflows added)
    imp2 = dst_client.post("/api/creator-packs/import", files={"file": ("solopreneur.realm-pack.zip", raw_zip, "application/zip")})
    assert imp2.status_code == 200 and imp2.json()["imported"]["workflows"] == 0


def test_import_restores_custom_agents_and_skips_retired_starters(tmp_path: Path) -> None:
    archive = _zip_from_entries({
        "pack.json": json.dumps({"schema_version": 1, "pack_id": "old-test", "name": "Old test pack"}),
        "agents/blomkvist/persona.md": "---\nid: blomkvist\nname: Edited Blomkvist\n---\nOld persona.\n",
        "agents/technical_editor/persona.md": "---\nid: technical_editor\nname: Technical Editor\n---\nNew persona.\n",
    })
    response = _client(tmp_path).post("/api/creator-packs/import", files={"file": ("old.zip", archive, "application/zip")})
    assert response.status_code == 200 and response.json()["imported"]["agents"] == 1
    assert (tmp_path / "agents" / "technical_editor" / "persona.md").is_file()
    assert not (tmp_path / "agents" / "blomkvist").exists()


def test_pack_import_rejects_scripts_traversal_symlinks_and_corrupt_zips(tmp_path: Path) -> None:
    client = _client(tmp_path)
    valid_manifest = json.dumps({"schema_version": 1, "pack_id": "bad-pack", "name": "Bad Pack"})

    # Reject executable Python/shell scripts inside ZIP
    evil_py = _zip_from_entries({"pack.json": valid_manifest, "skills/hack/run.py": "import os; os.system('id')"})
    assert client.post("/api/creator-packs/inspect", files={"file": ("evil.zip", evil_py, "application/zip")}).status_code == 400

    # Reject path traversal
    evil_trav = _zip_from_entries({"pack.json": valid_manifest, "../escape.md": "pwned"})
    assert client.post("/api/creator-packs/inspect", files={"file": ("trav.zip", evil_trav, "application/zip")}).status_code == 400

    # Reject symlinked ZIP entries
    evil_link = _zip_from_entries({"pack.json": valid_manifest, "skills/sym/SKILL.md": "/etc/passwd"}, symlink_entry="skills/sym/SKILL.md")
    assert client.post("/api/creator-packs/inspect", files={"file": ("link.zip", evil_link, "application/zip")}).status_code == 400

    # Reject hidden dotfiles, missing pack.json, and non-ZIP bytes
    evil_dot = _zip_from_entries({"pack.json": valid_manifest, ".env": "OPENAI_API_KEY=bad"})
    assert client.post("/api/creator-packs/inspect", files={"file": ("dot.zip", evil_dot, "application/zip")}).status_code == 400
    no_man = _zip_from_entries({"skills/ok/SKILL.md": "---\nname: Hi\n---\nBody"})
    assert client.post("/api/creator-packs/inspect", files={"file": ("noman.zip", no_man, "application/zip")}).status_code == 400
    assert client.post("/api/creator-packs/inspect", files={"file": ("bad.zip", b"not-a-zip", "application/zip")}).status_code == 400
    assert client.post("/api/creator-packs/export", json={"name": "Empty Pack"}).status_code == 400
