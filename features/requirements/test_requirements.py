"""Tests for Requirements Engineering Studio: CRUD, Hunter linter, Work Board push, baselines & exports."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.json_store import area_store_path
from features.requirements import router as req_router


def _client(root: Path, area: str = "knowledge_base") -> TestClient:
    app = FastAPI()
    app.include_router(req_router.build_router(lambda: root, lambda: area))
    return TestClient(app)


def test_crud_hunter_linter_duplicate_detection_and_exports(tmp_path: Path) -> None:
    client = _client(tmp_path)

    # Fresh area returns clean empty state without mutating disk
    ov0 = client.get("/api/requirements").json()
    assert ov0["items"] == [] and ov0["lint"]["avg_score"] == 100
    assert not area_store_path("knowledge_base", "requirements.json", tmp_path).exists()

    # 1. Create an intentionally vague requirement -> Hunter flags ambiguity, imperative, missing Gherkin & rationale
    r1 = client.post("/api/requirements/items", json={
        "title": "Fast search experience",
        "kind": "nfr", "priority": "must", "status": "draft",
        "statement": "The dashboard is fast, seamless, user-friendly etc for everyone.",
    })
    assert r1.status_code == 200
    assert r1.json()["item"]["id"] == "REQ-001"
    codes1 = {f["code"] for f in r1.json()["overview"]["lint"]["per_item"]["REQ-001"]["findings"]}
    assert {"ambiguous_terms", "weak_imperative", "missing_acceptance", "missing_rationale"} <= codes1
    assert r1.json()["overview"]["lint"]["per_item"]["REQ-001"]["score"] < 60

    # 2. Create a crisp EARS requirement with Gherkin, rationale & test_ref
    r2 = client.post("/api/requirements/items", json={
        "title": "Offline PDF indexing latency",
        "kind": "functional", "priority": "must", "status": "approved",
        "statement": "When a user drops a 5 MB PDF, the system shall index all chunks within 3 seconds offline.",
        "rationale": "Keeps local privacy-first search responsive without cloud roundtrips.",
        "stakeholder": "Solopreneur", "test_ref": "pytest::test_pdf_index",
        "linked_docs": ["architecture.md"],
        "acceptance": [{"scenario": "Index 5 MB PDF", "given": "local workspace active", "when": "user uploads 5 MB PDF", "then": "chunks appear within 3 seconds"}],
    })
    assert r2.status_code == 200 and r2.json()["item"]["id"] == "REQ-002"

    # Push REQ-002 to Work OS Board -> creates linked WorkTask & raises score to 100/100!
    board_path = area_store_path("knowledge_base", "work_board.json", tmp_path)
    board_path.parent.mkdir(parents=True, exist_ok=True)
    board_path.write_text(json.dumps({"tasks": [{"id": "tsk_keep", "title": "Existing Task"}]}), encoding="utf-8")

    pushed = client.post("/api/requirements/items/REQ-002/push-task")
    assert pushed.status_code == 200
    tid = pushed.json()["task_id"]
    board_tasks = json.loads(board_path.read_text(encoding="utf-8"))["tasks"]
    assert len(board_tasks) == 2 and any(t["id"] == "tsk_keep" for t in board_tasks)
    linked = next(t for t in board_tasks if t["id"] == tid)
    assert linked["title"] == "[REQ-002] Offline PDF indexing latency" and linked["priority"] == "high"
    assert pushed.json()["overview"]["lint"]["per_item"]["REQ-002"]["score"] == 100

    # 3. Duplicate detector flags a highly overlapping requirement
    r3 = client.post("/api/requirements/items", json={
        "title": "Offline PDF indexing latency target",
        "kind": "functional", "priority": "should", "status": "draft",
        "statement": "When a user drops a 5 MB PDF, the system shall index all chunks within 3 seconds offline.",
    })
    assert r3.status_code == 200 and r3.json()["item"]["id"] == "REQ-003"
    codes3 = {f["code"] for f in r3.json()["overview"]["lint"]["per_item"]["REQ-003"]["findings"]}
    assert "possible_duplicate" in codes3

    # Update vision & verify IEEE 29148 SRS, Gherkin .feature & Traceability CSV exports
    assert client.put("/api/requirements/vision", json={"project_vision": "Build a local-first knowledge OS."}).status_code == 200
    srs = client.get("/api/requirements/srs.md").text
    assert "# Software Requirements Specification (SRS)" in srs and "REQ-002" in srs and "Build a local-first knowledge OS." in srs
    feat = client.get("/api/requirements/acceptance.feature").text
    assert "@REQ-002 @must @functional" in feat and "Given local workspace active" in feat
    csv_txt = client.get("/api/requirements/traceability.csv").text
    assert "id,title,kind,priority,status,quality_score" in csv_txt and tid in csv_txt


def test_baselines_scope_drift_status_patch_delete_and_symlink_guard(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.post("/api/requirements/items", json={"title": "Auth lock", "statement": "The system shall lock local settings."}).status_code == 200
    assert client.post("/api/requirements/items", json={"title": "Export PDF", "statement": "The system shall export clean PDFs."}).status_code == 200

    # Freeze baseline v1.0
    bl = client.post("/api/requirements/baselines", json={"label": "v1.0-MVP", "notes": "Signed off"})
    assert bl.status_code == 200 and bl.json()["latest_diff"]["drift_count"] == 0
    bl_id = bl.json()["baselines"][0]["id"]

    # Modify REQ-001 status, delete REQ-002, add REQ-003 -> Scope Drift catches all 3!
    assert client.patch("/api/requirements/items/REQ-001/status", json={"status": "approved"}).status_code == 200
    assert client.delete("/api/requirements/items/REQ-002").status_code == 200
    r3 = client.post("/api/requirements/items", json={"title": "Offline backup", "statement": "The system shall snapshot daily."})
    diff = r3.json()["overview"]["latest_diff"]
    assert len(diff["added"]) == 1 and diff["added"][0]["id"] == "REQ-003"
    assert len(diff["removed"]) == 1 and diff["removed"][0]["id"] == "REQ-002"
    assert len(diff["modified"]) == 1 and diff["modified"][0]["id"] == "REQ-001"
    assert diff["drift_count"] == 3

    # 404 guards & baseline deletion
    assert client.patch("/api/requirements/items/REQ-999/status", json={"status": "draft"}).status_code == 404
    assert client.delete("/api/requirements/items/REQ-999").status_code == 404
    assert client.post("/api/requirements/items/REQ-999/push-task").status_code == 404
    assert client.delete(f"/api/requirements/baselines/{bl_id}").status_code == 200
    assert client.delete("/api/requirements/baselines/bl_missing").status_code == 404

    # Symlink guard
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    vault = tmp_path / "vault"
    req_path = area_store_path("knowledge_base", "requirements.json", vault)
    req_path.parent.mkdir(parents=True, exist_ok=True)
    req_path.symlink_to(outside)
    assert _client(vault).get("/api/requirements").status_code == 400
