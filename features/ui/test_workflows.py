"""Tests for Phase 3: Chat Branching (Fork), Cross-Examine markup, and Contradiction / Gap Scan."""

from collections.abc import AsyncIterator

import pytest
from fastapi.testclient import TestClient

from core.contracts import KnowledgeChunk, TutorConfig
from core.vault_analysis import analyze_workspace_gaps
from features.ui import app as ui_app


@pytest.mark.parametrize("failed", [False, True])
def test_internal_agent_handoff_uses_desktop_stream_contract(area_client: TestClient, monkeypatch: pytest.MonkeyPatch, failed: bool) -> None:
    async def stream(messages: list[dict[str, str]], config: TutorConfig, *, max_tokens: int) -> AsyncIterator[dict[str, object]]:
        assert isinstance(config, TutorConfig) and max_tokens > 0
        assert messages[0]["role"] == "system" and "Check this draft" in messages[1]["content"]
        yield {"type": "token", "delta": "The source supports "}
        if failed:
            yield {"type": "error", "detail": "Synthetic provider error."}
        else:
            yield {"type": "token", "delta": "the conclusion."}

    monkeypatch.setattr(ui_app, "stream_messages_events", stream)
    with TestClient(ui_app._build_local_app()) as client:
        response = client.post("/api/a2a/delegate", json={"from_agent": "saga", "to_agent": "wasp", "task": "Check this draft", "mode": "auto"})
    assert response.status_code == 200, response.text
    handoff = response.json()["handoff"]
    if failed:
        assert handoff["status"] == "dry_run" and "Synthetic provider error." in handoff["output"]
    else:
        assert handoff["status"] == "completed" and handoff["output"] == "The source supports the conclusion."


def test_vault_gap_analyzer_detects_conflicts_duplicates_and_orphans() -> None:
    shared_body = (
        "Deployment architecture details cover regional failover clusters, automated database snapshots, "
        "TLS certificate rotation schedules, observability dashboards, incident response runbooks, "
        "container image provenance checks, zero downtime canary deployments, and audit log retention."
    )
    chunks = [
        KnowledgeChunk(id="a-1", doc_id="plan_a", title="Plan A — Budget", file_path="plan_a.md", content=f"Budget: $50,000\nLaunch Year: 2025\n{shared_body}", tags=["security", "roadmap"]),
        KnowledgeChunk(id="b-1", doc_id="plan_b", title="Plan B — Budget", file_path="plan_b.md", content=f"Budget: $85,000\nLaunch Year: 2026\n{shared_body}", tags=["security", "roadmap"]),
        KnowledgeChunk(id="c-1", doc_id="ops_c", title="Ops Notes — Details", file_path="ops_c.md", content="Runbook checklist for incident recovery and monitoring.", tags=["security"]),
    ]
    report = analyze_workspace_gaps(chunks)
    conflicts = report["conflicts"]
    duplicates = report["duplicates"]
    orphans = report["orphan_topics"]
    assert isinstance(conflicts, list) and any(c["field"] == "Budget" for c in conflicts)
    assert isinstance(duplicates, list) and len(duplicates) == 1 and duplicates[0]["similarity"] >= 65
    assert isinstance(orphans, list) and any(o["topic"].lower() == "security" for o in orphans)


def test_chat_fork_and_gap_scan_endpoints(area_client: TestClient) -> None:
    assert area_client.post("/api/chats/orig/turn", json={"query": "Turn one", "ask_tutor": False}).status_code == 200
    assert area_client.post("/api/chats/orig/turn", json={"query": "Turn two", "ask_tutor": False}).status_code == 200
    forked = area_client.post("/api/chats/orig/fork", json={"turn_index": 0})
    assert forked.status_code == 200
    session = forked.json()["session"]
    assert session["chat_id"] != "orig" and len(session["turns"]) == 1 and session["turns"][0]["query"] == "Turn one"
    assert "(Branch)" in session["title"]
    assert area_client.get(f"/api/chats/{session['chat_id']}").status_code == 200
    assert len(area_client.get("/api/chats/orig").json()["turns"]) == 2
    assert area_client.post("/api/chats/orig/fork", json={"turn_index": 99}).status_code == 400

    # Gap scan route works cleanly on active workspace and rejects 0-workspace cleanly
    scan = area_client.post("/api/workspace/analyze-gaps")
    assert scan.status_code == 200 and scan.json()["total_guides"] >= 1
    assert area_client.delete("/api/workspace/knowledge_base").status_code == 200
    assert area_client.post("/api/workspace/analyze-gaps").status_code == 400
    html = area_client.get("/").text
    for marker in ('id="cross-examine-modal" closedby="any"', 'id="gap-analysis-modal" closedby="any"', "data-review-turn=", "data-fork-turn="):
        assert marker in html


def test_cross_examine_agent_override_and_instruction_prefix(area_client: TestClient) -> None:
    assert area_client.post("/api/agents/select", json={"agent_id": "salander"}).status_code == 200
    t1 = area_client.post("/api/chats/cx/turn", json={"query": "First question", "ask_tutor": False})
    assert t1.status_code == 200 and t1.json()["turns"][0]["agent_id"] == "salander"
    assert t1.json()["turns"][0]["agent_name"] == "Salander"
    t2 = area_client.post(
        "/api/chats/cx/turn",
        json={
            "query": "Second opinion from Erika — First question",
            "agent_id": "erika",
            "instruction_prefix": "Critically verify Salander's previous answer.",
            "ask_tutor": False,
        },
    )
    assert t2.status_code == 200
    turns = t2.json()["turns"]
    assert turns[0]["agent_name"] == "Salander"
    assert turns[1]["agent_id"] == "erika" and turns[1]["agent_name"] == "Erika"
    assert turns[1]["query"] == "Second opinion from Erika — First question"
    assert "Critically verify" not in turns[1]["query"]
