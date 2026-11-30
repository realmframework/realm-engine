"""Tests for 1-click Dev Services auto-discovery, custom CRUD, live logs, URL sniffing & guards."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from features.programming import dev_services_runner
from features.programming import router as prog_router


def test_dev_services_detect_custom_run_logs_url_sniff_and_traversal_guard(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path / "data"))
    ws = tmp_path / "repo"
    ws.mkdir()
    (ws / "docker-compose.yml").write_text(
        "services:\n  db:\n    image: postgres:16\n    ports:\n      - '5432:5432'\n  web:\n    image: nginx\n    ports:\n      - '3000:80'\n",
        encoding="utf-8",
    )
    fe = ws / "frontend"
    fe.mkdir()
    (fe / "package.json").write_text('{"scripts":{"dev":"vite","start":"next start"}}', encoding="utf-8")

    app = FastAPI()
    app.include_router(prog_router.build_router(lambda: tmp_path / "data", lambda: "kb", lambda: ws))
    client = TestClient(app)

    ov = client.get("/api/programming/services").json()
    names = {s["name"]: s for s in ov["services"]}
    assert "Docker Compose · Stack" in names
    assert "Docker · db" in names and names["Docker · db"]["url"] == ""
    assert "Docker · web" in names and names["Docker · web"]["url"] == "http://localhost:3000"
    assert "npm dev (frontend/)" in names and names["npm dev (frontend/)"]["url"] == "http://localhost:5173"
    assert "npm start (frontend/)" in names and names["npm start (frontend/)"]["url"] == "http://localhost:3000"

    py = sys.executable
    cmd = f'"{py}" -c "import time; print(\'UI ready at http://127.0.0.1:4321\', flush=True); time.sleep(10)"'
    saved = client.post("/api/programming/services/custom", json={"name": "Echo Dev", "kind": "custom", "command_text": cmd})
    assert saved.status_code == 200
    sid = saved.json()["custom"][0]["id"]
    try:
        gate = client.post("/api/programming/services/start", json={"service_id": sid})
        assert gate.status_code == 202 and gate.json()["needs_approval"] is True
        assert client.post("/api/programming/services/start", json={"service_id": sid, "approved": True}).status_code == 200
        detected = ""
        for _ in range(25):
            lg = client.get(f"/api/programming/services/{sid}/logs").json()
            if lg["detected_url"]:
                detected = lg["detected_url"]
                break
            time.sleep(0.08)
        assert detected == "http://127.0.0.1:4321"
        stopped = client.post("/api/programming/services/stop", json={"service_id": sid})
        assert stopped.status_code == 200 and stopped.json()["run"]["status"] == "stopped"
    finally:
        dev_services_runner.stop_all_services(ws)

    # Ad-hoc command execution via unknown service_id is completely removed (404)
    assert client.post("/api/programming/services/start", json={"service_id": "bad_x", "approved": True, "cwd_rel": "../outside", "command": [py, "-V"]}).status_code == 404
    assert client.delete(f"/api/programming/services/custom/{sid}").status_code == 200
