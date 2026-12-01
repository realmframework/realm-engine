"""Isolated vertical-slice tests for Calendar Scheduled Agent Routines (CRUD, Plans, Gates & Ticks)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import audit_log, autonomy, living_memory
from core.contracts import TutorConfig, WorkspaceConfig
from core.routine_contracts import RoutineCreateBody
from features.routines import router as r_router
from features.routines import service as r_service
from features.routines import store as r_store


async def _fake_stream(messages: list[dict[str, str]], _cfg: TutorConfig, **_kw: object) -> AsyncIterator[dict[str, object]]:
    _ = messages
    yield {"type": "token", "delta": "1. Finish Monday review.\n2. Ship Personal Autonomy Pack."}


@pytest.fixture()
def routines_client(tmp_path: Path) -> TestClient:
    kb = tmp_path / "knowledge_base"
    kb.mkdir()
    cfg = WorkspaceConfig(knowledge_dir="knowledge_base", active_dirs=["knowledge_base"], strict_local_only=True)
    app = FastAPI()
    app.include_router(
        r_router.build_router(
            lambda: cfg,
            _fake_stream,
            lambda: tmp_path,
            lambda _c: (lambda q: f"Notes matching: {q}"),
            lambda _c: (lambda title, _md: f"routines/{title}.md"),
        )
    )
    return TestClient(app)


def test_routines_crud_plan_tier_approval_and_briefing_delivery(routines_client: TestClient, tmp_path: Path) -> None:
    hdr = {"x-knowledge-area": "knowledge_base"}
    ins = routines_client.post("/api/routines/from-template/tpl_monday_kickoff", headers=hdr)
    assert ins.status_code == 200
    rid = ins.json()["item"]["id"]
    assert ins.json()["item"]["schedule_label"] == "Every Mon at 07:00"

    plan = routines_client.post(f"/api/routines/{rid}/plan", headers=hdr)
    assert plan.status_code == 200 and len(plan.json()["plan"]["steps"]) >= 2

    run1 = routines_client.post(f"/api/routines/{rid}/run", headers=hdr, json={"approved": False})
    assert run1.status_code == 200 and run1.json()["run"]["status"] == "completed"
    mem = living_memory.load_memory_state(tmp_path)
    assert any("Monday Weekly Kickoff" in b.title for b in mem.briefings)
    assert any(e["event"] == "routine_run" for e in audit_log.read_audit_events(tmp_path))

    # Tier 2 Codex Note under tier_1_only ceiling -> 202 needs_approval + Approve Briefing!
    autonomy.apply_autonomy_patch(tmp_path, scope="workspace", new_ceiling="tier_1_only")
    cr = routines_client.post("/api/routines", headers=hdr, json={
        "name": "Monday Codex Brief", "agent_id": "saga", "prompt": "Write Monday brief.",
        "schedule_kind": "weekly", "schedule_time": "07:00", "schedule_days": [1], "delivery_mode": "both",
    })
    assert cr.status_code == 200
    rid2 = cr.json()["item"]["id"]
    paused = routines_client.post(f"/api/routines/{rid2}/run", headers=hdr, json={"approved": False})
    assert paused.status_code == 202 and paused.json()["needs_approval"] is True
    mem2 = living_memory.load_memory_state(tmp_path)
    assert any(b.action_kind == "approve_routine" and b.action_payload == rid2 for b in mem2.briefings)

    resumed = routines_client.post(f"/api/routines/{rid2}/run", headers=hdr, json={"approved": True})
    assert resumed.status_code == 200 and resumed.json()["run"]["status"] == "completed"
    assert resumed.json()["run"]["artifact_path"].startswith("routines/")
    assert any(e["event"] == "routine_approval" for e in audit_log.read_audit_events(tmp_path))

    assert routines_client.delete(f"/api/routines/{rid}", headers=hdr).status_code == 200


@pytest.mark.asyncio
async def test_calendar_tick_dedupes_and_respects_admin_policy(tmp_path: Path) -> None:
    (tmp_path / "knowledge_base").mkdir()
    cfg = WorkspaceConfig(knowledge_dir="knowledge_base", active_dirs=["knowledge_base"], strict_local_only=True)
    p = r_store.routines_path("knowledge_base", tmp_path)
    st, _ = r_store.add_routine(r_store.load_routines(p), RoutineCreateBody(name="Mon Check", prompt="Plan week.", schedule_kind="weekly", schedule_time="07:00", schedule_days=[1]))
    r_store.save_routines(st, p)
    mon_0705 = datetime(2026, 11, 23, 7, 5, tzinfo=UTC)
    assert await r_service.tick_scheduled_routines(cfg, _fake_stream, root=tmp_path, now=mon_0705) == 1
    assert await r_service.tick_scheduled_routines(cfg, _fake_stream, root=tmp_path, now=mon_0705) == 0

    (tmp_path / "policy.json").write_text(json.dumps({"disable_scheduled_routines": True}), encoding="utf-8")
    mon_next = datetime(2026, 11, 30, 7, 5, tzinfo=UTC)
    assert await r_service.tick_scheduled_routines(cfg, _fake_stream, root=tmp_path, now=mon_next) == 0
