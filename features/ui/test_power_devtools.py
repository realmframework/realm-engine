"""End-to-end tests for Scalable AI & Models Hub, Postman-style API Lab, Browser Login Vault & Terminal Command Bookmarks."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import vault_store
from features.ui import app as ui_app


def _start_echo_server() -> tuple[HTTPServer, int]:
    class _Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            raw = self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode("utf-8")
            body = json.loads(raw or "{}")
            key = self.headers.get("X-Geraet-Schluessel", "")
            ok = key == "g-60150bc7e22cad7a917c" and body.get("ausweisNr") == "100500"
            out = json.dumps({"allowed": ok, "path": self.path, "richtung": body.get("richtung", "")}).encode("utf-8")
            self.send_response(200 if ok else 401)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, format: str, *args: object) -> None:
            pass

    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, int(srv.server_address[1])


def test_ai_hub_api_lab_browser_vault_and_terminal_snippets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    client = TestClient(ui_app._build_local_app())

    # 1. Scalable AI & Models Master-Detail Hub + typesafe leak fix + zero extra Settings role=tab
    html = client.get("/").text
    for marker in (
        'id="ai-subnav"', 'id="ai-subpane-providers"', 'id="ai-subpane-decisions"', 'id="ai-subpane-routing"',
        'id="prov-search-inp"', 'id="prov-filter-bar"', 'id="prov-builtin-wrap"', "PROVIDER_ORDER.includes(provider)",
        'id="pr-tab-apilab"', 'id="pr-panel-apilab"', 'id="al-send-btn"', 'id="al-curl-inp"',
        'id="bp-vault-btn"', 'id="bp-vault-popover"', 'id="bp-v-form"',
        'id="term-snippets-btn"', 'id="term-snippets-popover"', 'id="ts-form"',
    ):
        assert marker in html, f"Missing UI marker: {marker}"

    # 2. API Lab: real curl import (exact user command), Environment, Test User, live HTTP call & Suite runner
    srv, port = _start_echo_server()
    try:
        raw_curl = (
            "curl -sS -H 'X-Geraet-Schluessel: g-60150bc7e22cad7a917c' \\\n"
            "  -H 'Content-Type: application/json' \\\n"
            "  -d '{\"ausweisNr\":\"100500\",\"richtung\":\"rein\"}' \\\n"
            f"  http://127.0.0.1:{port}/api/zutritt"
        )
        imp = client.post("/api/programming/api-lab/import-curl", json={"curl": raw_curl, "collection": "Zutritt", "save": True})
        assert imp.status_code == 200, imp.text
        parsed = imp.json()["parsed"]
        assert parsed["method"] == "POST" and parsed["headers"]["X-Geraet-Schluessel"] == "g-60150bc7e22cad7a917c"

        env_r = client.post("/api/programming/api-lab/environments", json={"name": "Local Gate", "base_url": f"http://127.0.0.1:{port}", "variables": {"ausweis": "100500"}})
        assert env_r.status_code == 200
        env_id = env_r.json()["environment"]["id"]

        usr_r = client.post("/api/programming/api-lab/users", json={"label": "Gate #1", "role": "device", "auth_kind": "header", "header_name": "X-Geraet-Schluessel", "header_value": "g-60150bc7e22cad7a917c"})
        assert usr_r.status_code == 200
        usr_id = usr_r.json()["user"]["id"]

        send_r = client.post(
            "/api/programming/api-lab/send",
            json={
                "method": "POST", "url": "{{baseUrl}}/api/zutritt", "env_id": env_id, "user_id": usr_id,
                "body": '{"ausweisNr":"{{ausweis}}","richtung":"rein"}',
                "assertions": [{"kind": "status", "target": "status", "expected": "200"}, {"kind": "json_eq", "target": "allowed", "expected": "true"}],
            },
        )
        assert send_r.status_code == 200, send_r.text
        sd = send_r.json()
        assert sd["ok"] is True and sd["status"] == 200 and sd["passed"] is True and all(a["passed"] for a in sd["assertions"])

        suite_r = client.post("/api/programming/api-lab/run-suite", json={"env_id": env_id, "user_id": usr_id})
        assert suite_r.status_code == 200 and suite_r.json()["passed"] == 1
    finally:
        srv.shutdown()

    # 3. Browser Login Vault CRUD, origin matching, masked list vs reveal & React-safe autofill JS
    v_add = client.post("/api/browser/vault", json={"label": "Local Admin", "origin": "http://127.0.0.1:3000/login", "username": "admin@local", "password": "secret-password"})
    assert v_add.status_code == 200
    eid = v_add.json()["entry"]["id"]
    v_list = client.get("/api/browser/vault", params={"url": "http://127.0.0.1:3000/dashboard"}).json()["entries"]
    assert len(v_list) == 1 and v_list[0]["matches_current"] is True and "password" not in v_list[0]
    v_rev = client.get(f"/api/browser/vault/{eid}/reveal")
    assert v_rev.status_code == 200 and v_rev.json()["password"] == "secret-password"
    js = vault_store.build_autofill_js("admin@local", "secret-password", "http://127.0.0.1:3000")
    assert "HTMLInputElement.prototype" in js and "dispatchEvent" in js and "origin_mismatch" in js

    # 4. Terminal Command Bookmarks CRUD
    sn_add = client.post("/api/terminal/snippets", json={"title": "Zutritt Rein", "category": "API", "command": "curl -sS http://127.0.0.1:3000/api/zutritt"})
    assert sn_add.status_code == 200
    sid = sn_add.json()["snippet"]["id"]
    assert any(s["id"] == sid for s in client.get("/api/terminal/snippets").json()["snippets"])
    assert client.delete(f"/api/terminal/snippets/{sid}").status_code == 200

    # 5. Public mode strictly isolates all new local-only endpoints
    monkeypatch.setenv("REALM_MODE", "public")
    pub = TestClient(ui_app.build_public_app())
    assert pub.get("/api/programming/api-lab").status_code == 404
    assert pub.get("/api/browser/vault").status_code == 404
    assert pub.get("/api/terminal/snippets").status_code == 404
