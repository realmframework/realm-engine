"""Tests for A2A Agent Cards (/.well-known/agent.json), delegation rules & internal party handoffs."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import skills_store
from core.agent_presets import AgentPersona
from core.agentic_contracts import SkillSpec
from features.a2a import router as a2a_router
from features.a2a import service as a2a_service


def _client(root: Path, run_llm: a2a_service.RunHandoffLlmFn | None = None) -> TestClient:
    app = FastAPI()
    app.include_router(a2a_router.build_router(lambda: root, lambda: "knowledge_base", lambda: "saga", run_llm))
    return TestClient(app)


def test_well_known_agent_card_and_party_cards_include_classes_and_skills(tmp_path: Path) -> None:
    skills_store.write_skill(
        tmp_path,
        SkillSpec(
            slug="evidence-audit",
            name="Evidence Audit",
            description="Verify claims against citations.",
            triggers=["audit"],
            realm_classes=["hunter"],
            body="# Audit\n1. Check sources.",
        ),
    )
    client = _client(tmp_path)
    wk = client.get("/.well-known/agent.json")
    assert wk.status_code == 200
    body = wk.json()
    assert body["protocolVersion"] == "0.2" and body["name"] == "Saga"
    assert len(body["realmParty"]) >= 8

    cards = client.get("/api/a2a/cards").json()["cards"]
    by_id = {c["id"]: c for c in cards}
    assert "lisbeth" in by_id and by_id["lisbeth"]["realm_class"] == "hunter"
    assert any(s["id"] == "evidence-audit" for s in by_id["lisbeth"]["skills"])
    assert not any(s["id"] == "evidence-audit" for s in by_id["blomkvist"]["skills"])


def test_party_delegation_dry_run_live_llm_and_rule_blocking(tmp_path: Path) -> None:
    skills_store.write_skill(
        tmp_path,
        SkillSpec(slug="evidence-audit", name="Evidence Audit", triggers=["audit"], realm_classes=["hunter"], body="Check citations."),
    )
    calls: list[tuple[str, str]] = []

    def fake_llm(agent: AgentPersona, sys_prompt: str, brief: str) -> str:
        calls.append((agent.id, sys_prompt))
        return f"[{agent.name}] Audited brief cleanly."

    client = _client(tmp_path, run_llm=fake_llm)

    # Dry-run preview never calls LLM, resolves matched skills cleanly
    r_dry = client.post("/api/a2a/delegate", json={"from_agent": "saga", "to_agent": "lisbeth", "task": "Run an audit on our architecture", "mode": "dry_run"})
    assert r_dry.status_code == 200
    h_dry = r_dry.json()["handoff"]
    assert h_dry["status"] == "dry_run" and "evidence-audit" in h_dry["matched_skills"]
    assert calls == []

    # Live auto mode invokes specialist LLM with matched skill in system prompt
    r_live = client.post("/api/a2a/delegate", json={"from_agent": "saga", "to_agent": "lisbeth", "task": "Run an audit on security", "mode": "auto"})
    assert r_live.status_code == 200
    assert r_live.json()["handoff"]["status"] == "completed"
    assert "Audited brief cleanly." in r_live.json()["handoff"]["output"]
    assert len(calls) == 1 and calls[0][0] == "lisbeth" and '<active_skill slug="evidence-audit"' in calls[0][1]

    # Blocking delegation rule enforces 403
    r_rule = client.patch("/api/a2a/rules", json={"from_agent": "saga", "to_agent": "lisbeth", "allowed": False})
    assert r_rule.status_code == 200
    r_blk = client.post("/api/a2a/delegate", json={"from_agent": "saga", "to_agent": "lisbeth", "task": "Should be blocked", "mode": "dry_run"})
    assert r_blk.status_code == 403

    # Self-delegation (400) & unknown agent (404)
    assert client.post("/api/a2a/delegate", json={"from_agent": "saga", "to_agent": "saga", "task": "Loop"}).status_code == 400
    assert client.post("/api/a2a/delegate", json={"from_agent": "saga", "to_agent": "ghost", "task": "Hi"}).status_code == 404


def test_symlinked_a2a_state_is_rejected(tmp_path: Path) -> None:
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    vault = tmp_path / "vault"
    (vault / "ai_forge").mkdir(parents=True)
    (vault / "ai_forge" / "a2a_state.json").symlink_to(outside)
    client = _client(vault)
    assert client.get("/api/a2a").status_code == 400
