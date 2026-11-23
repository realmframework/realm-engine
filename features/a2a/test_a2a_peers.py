"""Tests for Opt-In External A2A Peer Discovery, SSRF/Local-Only Blocks & Tier 3 Player Approval."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from features.a2a import peers
from features.a2a import router as a2a_router


def _client(root: Path, *, local_only: bool) -> TestClient:
    app = FastAPI()
    app.include_router(a2a_router.build_router(lambda: root, lambda: "kb", lambda: "saga", is_local_only=lambda: local_only))
    return TestClient(app)


def test_external_a2a_peers_respect_local_only_lock_and_ssrf_blocks(tmp_path: Path) -> None:
    locked = _client(tmp_path, local_only=True)
    assert locked.get("/api/a2a/peers").json()["local_only"] is True
    assert locked.post("/api/a2a/peers", json={"base_url": "https://agent.example.com"}).status_code == 403

    unlocked = _client(tmp_path, local_only=False)
    for bad_url in ("http://127.0.0.1:9000", "http://169.254.169.254/latest", "file:///etc/passwd"):
        assert unlocked.post("/api/a2a/peers", json={"base_url": bad_url}).status_code == 400


def test_external_a2a_peer_discover_tier3_approval_and_send(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(peers, "resolve_pinned_url", lambda raw, **_kw: (raw, raw, "agent.example.com", "agent.example.com"))

    def fake_req(method: str, raw_url: str, *, auth_env_var: str = "", body: dict[str, object] | None = None, timeout: float = 10.0) -> dict[str, object]:
        if method == "GET" and raw_url.endswith("/.well-known/agent.json"):
            return {"name": "Research Scout", "description": "Remote A2A specialist", "url": "https://agent.example.com/a2a", "skills": [{"id": "s1"}, {"id": "s2"}]}
        assert method == "POST" and raw_url == "https://agent.example.com/a2a"
        assert isinstance(body, dict) and body.get("method") == "tasks/send"
        return {"result": {"status": "completed", "message": "Found 3 benchmarks (Bearer sk-secret1234567890)"}}

    monkeypatch.setattr(peers, "_pinned_request", fake_req)
    client = _client(tmp_path, local_only=False)

    # Discover remote peer card
    r_add = client.post("/api/a2a/peers", json={"base_url": "https://agent.example.com"})
    assert r_add.status_code == 200 and r_add.json()["ok"] is True
    peer = r_add.json()["peer"]
    assert peer["name"] == "Research Scout" and peer["skills_count"] == 2 and peer["rpc_url"] == "https://agent.example.com/a2a"

    # Outbound send requires REALM Tier 3 Player Approval (202 Accepted) first
    r_t3 = client.post(f"/api/a2a/peers/{peer['id']}/send", json={"from_agent": "lisbeth", "task": "Compare pricing", "approved": False})
    assert r_t3.status_code == 202 and r_t3.json()["needs_approval"] is True

    # Approved send executes cleanly, scrubs secret tokens, and marks external_reach=True
    r_ok = client.post(f"/api/a2a/peers/{peer['id']}/send", json={"from_agent": "lisbeth", "task": "Compare pricing", "approved": True})
    assert r_ok.status_code == 200 and r_ok.json()["needs_approval"] is False
    call = r_ok.json()["call"]
    assert call["status"] == "completed" and call["external_reach"] is True
    assert "sk-secret1234567890" not in call["output"] and "[REDACTED]" in call["output"]

    # Delete peer cleanly
    assert client.delete(f"/api/a2a/peers/{peer['id']}").status_code == 200
    assert client.delete(f"/api/a2a/peers/{peer['id']}").status_code == 404


def test_symlinked_a2a_peers_store_rejected(tmp_path: Path) -> None:
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    vault = tmp_path / "vault"
    (vault / "ai_forge").mkdir(parents=True)
    (vault / "ai_forge" / "a2a_peers.json").symlink_to(outside)
    assert _client(vault, local_only=False).get("/api/a2a/peers").status_code == 400
