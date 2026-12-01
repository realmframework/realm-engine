"""Tests for REALM v2.0 Autonomy Engine, Patch rules, Git, Presets, DECISIONS/ & Spec-to-Code."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import agent_personas, autonomy
from core.json_store import area_store_path
from features.programming import router as prog_router


def _client(root: Path, cwd: Path, area: str = "knowledge_base") -> TestClient:
    app = FastAPI()
    app.include_router(prog_router.build_router(lambda: root, lambda: area, lambda: cwd))
    return TestClient(app)


def _init_git_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    for cmd in (
        ["git", "init", "-b", "main"],
        ["git", "config", "user.email", "player@realm.local"],
        ["git", "config", "user.name", "REALM Player"],
    ):
        subprocess.run(cmd, cwd=str(repo), check=True, capture_output=True)
    (repo / "README.md").write_text("# Demo Repo\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=str(repo), check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=str(repo), check=True, capture_output=True)


def test_autonomy_tiers_evidence_patch_rules_and_runner_gating(tmp_path: Path) -> None:
    vault, repo = tmp_path / "vault", tmp_path / "repo"
    repo.mkdir()
    client = _client(vault, repo)

    # Default ceiling is Standard REALM v2.0 (tier_1_2)
    aut0 = client.get("/api/autonomy").json()
    assert aut0["workspace_ceiling"] == "tier_1_2"
    st0 = autonomy.load_autonomy_state(vault)
    assert autonomy.evaluate_action(st0, "tier_1")["allowed"] is True
    assert autonomy.evaluate_action(st0, "tier_2")["allowed"] is True
    assert autonomy.evaluate_action(st0, "tier_3")["needs_approval"] is True

    # Elevating WITHOUT evidence MUST fail (REALM v2.0 Patch rule)
    bad_up = client.post("/api/autonomy/patch", json={"scope": "workspace", "new_ceiling": "tier_1_3_patched", "evidence": ""})
    assert bad_up.status_code == 400

    # Tightening to review_all requires no evidence and immediately gates even Tier 1 presets!
    tight = client.post("/api/autonomy/patch", json={"scope": "workspace", "new_ceiling": "review_all", "note": "Careful session"})
    assert tight.status_code == 200 and tight.json()["autonomy"]["workspace_ceiling"] == "review_all"

    gate_run = client.post("/api/programming/run", json={"preset_id": "env_check", "approved": False})
    assert gate_run.status_code == 202 and gate_run.json()["needs_approval"] is True

    ok_run = client.post("/api/programming/run", json={"preset_id": "env_check", "approved": True})
    assert ok_run.status_code == 200 and ok_run.json()["run"]["exit_code"] == 0 and ok_run.json()["run"]["approved_by_player"] is True
    assert client.post("/api/programming/run", json={"preset_id": "nonexistent"}).status_code == 404

    # Per-agent elevation WITH evidence succeeds & logs immutable Patch
    up = client.post("/api/autonomy/patch", json={
        "scope": "agent:plague", "new_ceiling": "tier_1_3_patched",
        "evidence": "30 consecutive green pytest/ruff runs with zero rollbacks",
    })
    assert up.status_code == 200
    assert up.json()["autonomy"]["agent_ceilings"]["plague"] == "tier_1_3_patched"
    assert len(up.json()["autonomy"]["patches"]) == 2


def test_git_tier3_commit_realm_decisions_supersede_spec_handoff_and_v2_character(tmp_path: Path) -> None:
    vault, repo = tmp_path / "vault", tmp_path / "repo"
    _init_git_repo(repo)
    (repo / "README.md").write_text("# Demo Repo\nUpdated line.\n", encoding="utf-8")
    client = _client(vault, repo)

    # Read-only Git overview works unconditionally & shows diff
    ov = client.get("/api/programming").json()
    assert ov["git"]["is_repo"] is True and ov["git"]["clean"] is False
    assert "Updated line." in ov["git"]["diff"]

    # Tier 3 commit gated under default tier_1_2 -> 409 until Player approves
    c_gate = client.post("/api/programming/commit", json={"message": "feat: update readme", "approved": False})
    assert c_gate.status_code == 202 and c_gate.json()["needs_approval"] is True
    c_ok = client.post("/api/programming/commit", json={"message": "feat: update readme", "approved": True})
    assert c_ok.status_code == 200 and c_ok.json()["overview"]["git"]["clean"] is True

    # Official REALM v2.0 DECISIONS/ append-only ledger + Supersede
    d1 = client.post("/api/programming/decisions", json={
        "subject": "Use SQLite FTS5", "what_decided": "Store full-text index in local SQLite FTS5.",
        "rests_on": "Zero external daemon, sub-20ms offline search.", "reverses_if": "Vault exceeds 500k chunks.",
        "review_date": "2027-Q1",
    })
    assert d1.status_code == 200 and d1.json()["decision"]["id"] == "DEC-001"
    f1 = vault / "knowledge_base" / "DECISIONS" / d1.json()["decision"]["file_name"]
    assert f1.is_file() and "## What Would Reverse It" in f1.read_text(encoding="utf-8")

    d2 = client.post("/api/programming/decisions", json={
        "subject": "Add hybrid vector rerank", "what_decided": "Combine FTS5 with local dense embeddings.",
        "rests_on": "Semantic recall improved by 34% in benchmarks.", "reverses_if": "RAM usage exceeds 1 GB.",
        "supersedes_id": "DEC-001",
    })
    assert d2.status_code == 200 and d2.json()["decision"]["id"] == "DEC-002"
    decs = {d["id"]: d for d in d2.json()["overview"]["decisions"]}
    assert decs["DEC-001"]["status"] == "superseded" and decs["DEC-001"]["superseded_by"] == "DEC-002"
    assert "superseded_by: DEC-002" in f1.read_text(encoding="utf-8")

    # Spec-to-Code handoff from Requirements Studio store
    req_path = area_store_path("knowledge_base", "requirements.json", vault)
    req_path.parent.mkdir(parents=True, exist_ok=True)
    req_path.write_text(json.dumps({"items": [{"id": "REQ-001", "title": "Offline auth", "statement": "The system shall stay local.", "acceptance": [{"id": "ac1", "scenario": "Local only", "given": "lock on", "when": "request runs", "then": "no cloud call"}]}]}), encoding="utf-8")
    ho = client.get("/api/programming/spec-handoff/REQ-001")
    assert ho.status_code == 200 and "Warrior Execution Brief" in ho.json()["checklist_md"] and "def test_req_001()" in ho.json()["test_stub_py"]

    # REALM v2.0 multi-class Character File persistence (Mode, Reach, Owes Back)
    ag = agent_personas.save_agent(vault, name="Scout", realm_class="hunter", secondary_classes=["mage"], mode="summoned", reach=True, owes_back="Source-tagged findings in INTELLIGENCE/")
    assert ag.secondary_classes == ["mage"] and ag.mode == "summoned" and ag.reach is True and "INTELLIGENCE/" in ag.owes_back

    # Symlink guard on programming.json
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    v2 = tmp_path / "vault2"
    pp = area_store_path("knowledge_base", "programming.json", v2)
    pp.parent.mkdir(parents=True, exist_ok=True)
    pp.symlink_to(outside)
    assert _client(v2, repo).get("/api/programming").status_code == 400


def test_frozen_runner_presets_never_invoke_app_binary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    import sys

    from core import runtime
    from features.programming import runner

    monkeypatch.setattr(runtime, "is_frozen", lambda: True)
    monkeypatch.setattr(runner.shutil, "which", lambda cmd: "/usr/bin/python3" if cmd == "python3" else None)
    presets = runner.detect_presets(tmp_path)
    assert presets and presets[0].command[0] == "/usr/bin/python3"
    assert presets[0].command[0] != sys.executable

