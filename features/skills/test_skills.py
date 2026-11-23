"""Tests for file-first SKILL.md authoring, progressive disclosure & symlink safety."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import skills_store
from core.json_store import area_store_path
from features.skills import router as skills_router


def _client(root: Path) -> TestClient:
    app = FastAPI()
    app.include_router(skills_router.build_router(lambda: root, lambda: "knowledge_base"))
    return TestClient(app)


def test_empty_skills_adds_zero_prompt_tokens_and_lists_templates(tmp_path: Path) -> None:
    client = _client(tmp_path)
    ov = client.get("/api/skills").json()
    assert ov["skills"] == [] and ov["count"] == 0 and len(ov["templates"]) == 3
    assert skills_store.build_skills_prompt_block(tmp_path, query="anything") == ""
    assert not (tmp_path / "skills").exists()


def test_skill_crud_and_progressive_disclosure_matching(tmp_path: Path) -> None:
    client = _client(tmp_path)
    r1 = client.post(
        "/api/skills",
        json={
            "name": "Architecture Review",
            "description": "Audit specs for modularity & trade-offs.",
            "triggers": ["architecture review", "adr"],
            "realm_classes": ["mage", "warrior"],
            "body": "# Steps\n1. Identify coupling.\n2. Propose minimal fixes.",
        },
    )
    assert r1.status_code == 200
    slug = r1.json()["skill"]["slug"]
    assert slug == "architecture-review"
    skill_md = tmp_path / "skills" / "architecture-review" / "SKILL.md"
    assert skill_md.is_file() and "triggers: architecture review, adr" in skill_md.read_text(encoding="utf-8")

    # Unrelated prompt -> compact index ONLY (zero full body loaded!)
    m_idle = client.post("/api/skills/test-match", json={"query": "hello world", "realm_class": "mage"}).json()
    assert m_idle["eligible_slugs"] == ["architecture-review"]
    assert m_idle["triggered_slugs"] == []
    assert "<available_skills>" in m_idle["prompt_preview"]
    assert "<active_skill" not in m_idle["prompt_preview"]

    # Trigger phrase -> full body loaded on demand
    m_hit = client.post("/api/skills/test-match", json={"query": "Run an architecture review on phase 4", "realm_class": "mage"}).json()
    assert m_hit["triggered_slugs"] == ["architecture-review"]
    assert '<active_skill slug="architecture-review"' in m_hit["prompt_preview"]
    assert "Identify coupling." in m_hit["prompt_preview"]

    # Explicit /skill:<slug> also triggers full load
    m_exp = client.post("/api/skills/test-match", json={"query": "Check this /skill:architecture-review", "realm_class": "warrior"}).json()
    assert m_exp["triggered_slugs"] == ["architecture-review"]

    # Class restriction excludes unmatched REALM class (bard)
    m_cls = client.post("/api/skills/test-match", json={"query": "architecture review", "realm_class": "bard"}).json()
    assert m_cls["eligible_slugs"] == [] and m_cls["triggered_slugs"] == []

    # Toggle disabled excludes skill cleanly
    tog = client.patch("/api/skills/architecture-review/toggle", json={"enabled": False})
    assert tog.status_code == 200 and tog.json()["overview"]["enabled_count"] == 0
    assert skills_store.build_skills_prompt_block(tmp_path, query="architecture review") == ""

    # Delete removes file and empty folder; unknown returns 404
    assert client.delete("/api/skills/architecture-review").status_code == 200
    assert not skill_md.exists()
    assert client.delete("/api/skills/architecture-review").status_code == 404
    assert client.patch("/api/skills/missing/toggle", json={"enabled": True}).status_code == 404


def test_symlinked_skill_md_is_rejected(tmp_path: Path) -> None:
    outside = tmp_path / "outside.md"
    outside.write_text("# secret", encoding="utf-8")
    vault = tmp_path / "vault"
    folder = vault / "skills" / "evil-skill"
    folder.mkdir(parents=True)
    (folder / "SKILL.md").symlink_to(outside)
    client = _client(vault)
    assert client.get("/api/skills").status_code == 400
    assert client.post("/api/skills", json={"slug": "evil-skill", "name": "Evil", "body": "x"}).status_code == 400


def test_skill_synthesizer_from_brief_chat_and_workflow(tmp_path: Path) -> None:
    import json

    client = _client(tmp_path)
    # 1. Brief wizard
    r_br = client.post("/api/skills/synthesize", json={"source_kind": "brief", "content": "Audit release checklists for missing tests and changelog items", "realm_classes": ["warrior"]})
    assert r_br.status_code == 200
    d_br = r_br.json()["draft"]
    assert d_br["realm_classes"] == ["warrior"] and "## Execution Protocol" in d_br["body"]

    # 2. Chat converter
    r_ch = client.post("/api/skills/synthesize", json={"source_kind": "chat", "title": "Weekly Review", "content": "User: Summarize overdue tasks\nAssistant: Done\nUser: Propose 3 priorities"})
    assert r_ch.status_code == 200
    d_ch = r_ch.json()["draft"]
    assert d_ch["slug"] == "weekly-review" and "Summarize overdue tasks" in d_ch["body"]

    # 3. Workflow converter (reads workflows.json + infers REALM class from referenced agent)
    wf_path = area_store_path("knowledge_base", "workflows.json", tmp_path)
    wf_path.parent.mkdir(parents=True, exist_ok=True)
    wf_path.write_text(json.dumps({
        "workflows": [{
            "id": "wf_audit", "name": "Security Audit Flow", "description": "Check vault risks",
            "created_at": "2026-01-01T00:00:00Z", "updated_at": "2026-01-01T00:00:00Z",
            "nodes": [
                {"id": "n1", "kind": "trigger", "label": "Start"},
                {"id": "n2", "kind": "vault_search", "label": "Find configs", "config": {"query": "security policy"}},
                {"id": "n3", "kind": "run_agent", "label": "Lisbeth review", "config": {"agent_id": "lisbeth", "prompt": "Find flaws"}},
            ],
            "edges": [{"id": "e1", "source": "n1", "target": "n2"}, {"id": "e2", "source": "n2", "target": "n3"}],
        }],
    }), encoding="utf-8")
    src = client.get("/api/skills/sources").json()
    assert len(src["workflows"]) == 1 and src["workflows"][0]["id"] == "wf_audit"
    r_wf = client.post("/api/skills/synthesize", json={"source_kind": "workflow", "workflow_id": "wf_audit"})
    assert r_wf.status_code == 200
    d_wf = r_wf.json()["draft"]
    assert d_wf["slug"] == "security-audit-flow" and "hunter" in d_wf["realm_classes"] and "security policy" in d_wf["body"]
    assert client.post("/api/skills/synthesize", json={"source_kind": "workflow", "workflow_id": "missing"}).status_code == 404
