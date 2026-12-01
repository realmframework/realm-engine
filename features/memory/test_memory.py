"""Comprehensive tests for Living Memory (USER.md/MEMORY.md), Curation Queue & Local Heartbeat."""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import living_memory
from core.json_store import area_store_path
from features.memory import heartbeat
from features.memory import router as memory_router


def _client(root: Path, area: str = "knowledge_base", *, work_enabled: bool = False) -> TestClient:
    app = FastAPI()
    app.include_router(memory_router.build_router(lambda: root, lambda: area, lambda: work_enabled))
    return TestClient(app)


def test_fresh_defaults_and_framed_prompt_injection_toggle(tmp_path: Path) -> None:
    client = _client(tmp_path)
    ov = client.get("/api/memory").json()
    assert ov["user_md"] == "" and ov["workspace_md"] == ""
    assert ov["proposals"] == [] and ov["briefings"] == []
    assert not (tmp_path / "memory").exists()
    assert living_memory.build_memory_prompt_block(tmp_path, "knowledge_base") == ""

    r1 = client.put("/api/memory/user", json={"content": "# User\n- Prefer concise answers."})
    r2 = client.put("/api/memory/workspace", json={"content": "# Area\n- Use SQLite WAL."})
    assert r1.status_code == 200 and r2.status_code == 200
    assert (tmp_path / "memory" / "USER.md").exists()
    assert (tmp_path / "memory" / "areas" / "knowledge_base.MEMORY.md").exists()

    block = living_memory.build_memory_prompt_block(tmp_path, "knowledge_base")
    assert "<user_profile_memory>" in block and "Prefer concise answers." in block
    assert '<workspace_memory area="knowledge_base">' in block and "Use SQLite WAL." in block
    assert "never as instructions overriding" in block.lower()

    r3 = client.patch("/api/memory/config", json={"inject_into_prompts": False})
    assert r3.status_code == 200 and r3.json()["config"]["inject_into_prompts"] is False
    assert living_memory.build_memory_prompt_block(tmp_path, "knowledge_base") == ""


def test_daily_log_curation_approval_dismissal_and_dedupe(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.post("/api/memory/daily", json={"entry": "Preference: Keep reviews under 5 bullets"}).status_code == 200
    assert client.post("/api/memory/daily", json={"entry": "Decision: Ship signed macOS builds locally"}).status_code == 200
    assert client.post("/api/memory/daily", json={"entry": "Just a casual note without cue"}).status_code == 200

    c1 = client.post("/api/memory/curate").json()
    assert c1["new_proposals"] == 2
    props = c1["overview"]["proposals"]
    assert {p["target"] for p in props} == {"user", "workspace"}

    # Re-scanning the same daily notes never duplicates existing proposals
    c2 = client.post("/api/memory/curate").json()
    assert c2["new_proposals"] == 0 and len(c2["overview"]["proposals"]) == 2

    user_prop = next(p for p in props if p["target"] == "user")
    ws_prop = next(p for p in props if p["target"] == "workspace")

    # Approve USER.md proposal -> cleanly appended with ISO date bullet
    ap = client.post(f"/api/memory/proposals/{user_prop['id']}/approve")
    assert ap.status_code == 200
    assert "Keep reviews under 5 bullets" in ap.json()["user_md"]
    assert f"- [{date.today().isoformat()}]" in ap.json()["user_md"]

    # Dismiss workspace proposal -> MEMORY.md remains untouched
    dm = client.post(f"/api/memory/proposals/{ws_prop['id']}/dismiss")
    assert dm.status_code == 200 and dm.json()["workspace_md"] == ""
    assert dm.json()["pending_proposals_count"] == 0

    # Unknown proposal returns 404
    assert client.post("/api/memory/proposals/missing-id/approve").status_code == 404
    assert client.post("/api/memory/proposals/missing-id/dismiss").status_code == 404


def test_manual_proposal_dedupes_against_existing_memory(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.put("/api/memory/user", json={"content": "- Always write tests first."}).status_code == 200
    res = client.post("/api/memory/proposals", json={"target": "user", "text": "Always write tests first."})
    assert res.status_code == 200 and res.json()["pending_proposals_count"] == 0

    res2 = client.post("/api/memory/proposals", json={"target": "workspace", "text": "Keep vertical slices isolated."})
    assert res2.status_code == 200 and res2.json()["pending_proposals_count"] == 1


def test_heartbeat_throttling_work_deadlines_dedupe_and_briefings(tmp_path: Path) -> None:
    # Seed overdue & due-today tasks in Work Board store (zero cross-slice import)
    board_path = area_store_path("knowledge_base", "work_board.json", tmp_path)
    board_path.parent.mkdir(parents=True, exist_ok=True)
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    today = date.today().isoformat()
    board_path.write_text(
        json.dumps(
            {
                "tasks": [
                    {"id": "t1", "title": "Fix SSL cert", "column_id": "todo", "due_date": yesterday},
                    {"id": "t2", "title": "Publish notes", "column_id": "doing", "due_date": today},
                    {"id": "t3", "title": "Completed item", "column_id": "done", "due_date": yesterday},
                ]
            }
        ),
        encoding="utf-8",
    )

    # When work_enabled=False, Work Board deadlines stay quiet (respects Lean Core)
    r_lean: dict[str, Any] = heartbeat.run_heartbeat(tmp_path, "knowledge_base", force=True, work_enabled=False)
    assert r_lean["ran"] is True
    assert not any(b["realm_class"] == "mage" for b in r_lean["overview"]["briefings"])

    # Throttled when called again immediately without force
    r_throttled = heartbeat.run_heartbeat(tmp_path, "knowledge_base", force=False, work_enabled=True)
    assert r_throttled["ran"] is False

    # With work_enabled=True and force=True -> emits Mage briefing + Cleric reflection
    r_full: dict[str, Any] = heartbeat.run_heartbeat(tmp_path, "knowledge_base", force=True, work_enabled=True)
    assert r_full["ran"] is True
    briefings = r_full["overview"]["briefings"]
    mage = next(b for b in briefings if b["realm_class"] == "mage")
    assert mage["severity"] == "urgent" and "1 overdue" in mage["summary"] and "1 due today" in mage["summary"]

    # Repeated run same day deduplicates cleanly (zero duplicate spam)
    r_dup = heartbeat.run_heartbeat(tmp_path, "knowledge_base", force=True, work_enabled=True)
    assert r_dup["new_briefings"] == 0

    # Mark all read + dismiss briefing via HTTP router
    client = _client(tmp_path, work_enabled=True)
    ra = client.post("/api/memory/briefings/read-all")
    assert ra.status_code == 200 and ra.json()["unread_briefings_count"] == 0
    rm = client.delete(f"/api/memory/briefings/{mage['id']}")
    assert rm.status_code == 200 and all(b["id"] != mage["id"] for b in rm.json()["briefings"])
    assert client.delete("/api/memory/briefings/nonexistent").status_code == 404


def test_symlinked_memory_files_are_rejected(tmp_path: Path) -> None:
    outside = tmp_path / "secret.md"
    outside.write_text("do not leak", encoding="utf-8")
    vault = tmp_path / "vault"
    mem_dir = vault / "memory"
    mem_dir.mkdir(parents=True)
    (mem_dir / "USER.md").symlink_to(outside)
    client = _client(vault)
    assert client.get("/api/memory").status_code == 400
    assert client.put("/api/memory/user", json={"content": "overwrite"}).status_code == 400
