"""Unit & API tests for Opt-In Messaging Channels Bridge (Parser, Applier, Auth & Telegram)."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import autonomy
from features.channels import parser, router, service, telegram


def _make_client(root: Path, *, area: str = "knowledge_base", local_only: bool = True) -> tuple[TestClient, dict[str, bool]]:
    state = {"local_only": local_only}
    (root / area).mkdir(parents=True, exist_ok=True)
    app = FastAPI()
    app.include_router(router.build_router(lambda: root, lambda: area, lambda: state["local_only"]))
    return TestClient(app), state


def test_offline_parser_extracts_health_tasks_and_notes() -> None:
    h = parser.parse_capture_message("78.2kg, 500ml water, 7.5h sleep, stood 45min, 6k run 35min", date_iso="2026-11-23")
    assert len(h) == 1 and h[0].target == "health"
    assert h[0].data["weight"] == 78.2 and h[0].data["water_delta_ml"] == 500
    assert h[0].data["sleep_hours"] == 7.5 and h[0].data["standing_delta_min"] == 45
    assert isinstance(h[0].data["workout"], dict) and h[0].data["workout"]["duration_min"] == 35

    sym = parser.parse_capture_message("symptom: mild headache", date_iso="2026-11-23")
    assert sym[0].target == "health" and sym[0].data["symptom"] == "mild headache"

    tsk = parser.parse_capture_message("task: Review launch plan due 2026-12-01 #high")
    assert tsk[0].target == "work_task" and tsk[0].data["due_date"] == "2026-12-01" and tsk[0].data["priority"] == "high"

    note = parser.parse_capture_message("note: Draft onboarding checklist")
    assert note[0].target == "codex_note" and note[0].data["text"] == "Draft onboarding checklist"

    fb = parser.parse_capture_message("Random idea for Q1")
    assert fb[0].target == "codex_note"


def test_queue_approve_and_applier_writes_health_work_and_codex(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)
    r1 = client.post("/api/channels/capture", json={"text": "77.5kg, 500ml water, 6k run 30min", "channel": "simulator"})
    assert r1.status_code == 200 and r1.json()["item"]["status"] == "pending"
    item1 = r1.json()["item"]["id"]
    ap1 = client.post(f"/api/channels/items/{item1}/approve")
    assert ap1.status_code == 200 and ap1.json()["item"]["status"] == "applied"
    health = json.loads((tmp_path / "modules" / "health_vitality" / "health.json").read_text(encoding="utf-8"))
    assert health["daily_logs"][0]["weight"] == 77.5 and health["daily_logs"][0]["water_ml"] == 500
    assert health["workouts"][0]["duration_min"] == 30

    r2 = client.post("/api/channels/capture", json={"text": "task: Ship v1 due 2026-12-05 #urgent", "channel": "shortcut"})
    ap2 = client.post(f"/api/channels/items/{r2.json()['item']['id']}/approve")
    assert ap2.status_code == 200
    board = json.loads((tmp_path / "knowledge_base" / "work_board.json").read_text(encoding="utf-8"))
    assert board["tasks"][0]["title"] == "Ship v1" and board["tasks"][0]["priority"] == "urgent"

    r3 = client.post("/api/channels/capture", json={"text": "note: Solo founder milestone", "channel": "webhook"})
    ap3 = client.post(f"/api/channels/items/{r3.json()['item']['id']}/approve")
    assert ap3.status_code == 200
    inbox_md = (tmp_path / "knowledge_base" / "inbox" / "mobile-inbox.md").read_text(encoding="utf-8")
    assert "Solo founder milestone" in inbox_md

    r4 = client.post("/api/channels/capture", json={"text": "note: Discard me", "channel": "simulator"})
    dis = client.post(f"/api/channels/items/{r4.json()['item']['id']}/dismiss")
    assert dis.status_code == 200 and dis.json()["item"]["status"] == "dismissed"


def test_auto_apply_honors_realm_autonomy_tiers(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)
    assert client.patch("/api/channels/config", json={"auto_apply_captures": True}).status_code == 200
    # Default tier_1_2 allows automatic Tier 1 application
    r1 = client.post("/api/channels/capture", json={"text": "note: Instant note", "channel": "shortcut"})
    assert r1.status_code == 200 and r1.json()["item"]["status"] == "applied"
    # Switching global REALM autonomy to review_all forces pending review
    autonomy.apply_autonomy_patch(tmp_path, scope="workspace", new_ceiling="review_all")
    r2 = client.post("/api/channels/capture", json={"text": "note: Must queue", "channel": "shortcut"})
    assert r2.status_code == 200 and r2.json()["item"]["status"] == "pending"


def test_webhook_bearer_auth_token_rotation_and_0600_permissions(tmp_path: Path) -> None:
    client, _ = _make_client(tmp_path)
    assert client.post("/api/channels/webhook", json={"text": "note: Unauth"}).status_code == 401
    rot = client.post("/api/channels/webhook-token/rotate")
    assert rot.status_code == 200
    token = rot.json()["token"]
    assert token.startswith("rlm_")
    if os.name == "posix":
        assert ((tmp_path / ".channels_secrets.json").stat().st_mode & 0o777) == 0o600

    ok = client.post("/api/channels/webhook", json={"text": "500ml water", "channel": "webhook"}, headers={"Authorization": f"Bearer {token}"})
    assert ok.status_code == 200 and ok.json()["item"]["parsed_actions"][0]["target"] == "health"

    assert client.patch("/api/channels/config", json={"webhook_enabled": False}).status_code == 200
    assert client.post("/api/channels/webhook", json={"text": "500ml water"}, headers={"Authorization": f"Bearer {token}"}).status_code == 403


def test_telegram_local_lock_fail_closed_allowlist_and_tier3_reply(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client, state = _make_client(tmp_path, local_only=True)
    # Local-Only Lock blocks polling & replies with 403
    assert client.post("/api/channels/telegram/poll").status_code == 403
    assert client.post("/api/channels/telegram/reply", json={"chat_id": "111", "text": "Hi"}).status_code == 403

    state["local_only"] = False
    assert client.post("/api/channels/telegram/token", json={"bot_token": "123456:TEST_TOKEN"}).status_code == 200
    # Fail-closed: empty allowlist refuses to poll (400)
    assert client.post("/api/channels/telegram/poll").status_code == 400

    assert client.patch("/api/channels/config", json={"telegram_allowed_chat_ids": ["111"]}).status_code == 200
    sent_calls: list[tuple[str, dict[str, object]]] = []

    def fake_tg_call(_tok: str, method: str, payload: dict[str, object], **_kw: object) -> dict[str, object]:
        sent_calls.append((method, payload))
        if method == "getUpdates":
            return {
                "ok": True,
                "result": [
                    {"update_id": 10, "message": {"chat": {"id": 999}, "from": {"first_name": "Stranger"}, "text": "evil"}},
                    {"update_id": 11, "message": {"chat": {"id": 111}, "from": {"first_name": "Luis"}, "text": "79.0kg 400ml water"}},
                ],
            }
        return {"ok": True, "result": {"message_id": 77}}

    monkeypatch.setattr(telegram, "_tg_call", fake_tg_call)
    poll = client.post("/api/channels/telegram/poll")
    assert poll.status_code == 200 and poll.json()["received"] == 1
    assert poll.json()["overview"]["items"][0]["sender"] == "Luis"

    # Tier 3 reply requires explicit Player approval (202)
    r_gate = client.post("/api/channels/telegram/reply", json={"chat_id": "111", "text": "Logged!"})
    assert r_gate.status_code == 202 and r_gate.json()["needs_approval"] is True
    # Approved reply to non-allowlisted chat -> 403
    r_bad = client.post("/api/channels/telegram/reply", json={"chat_id": "999", "text": "Nope", "approved": True})
    assert r_bad.status_code == 403
    # Approved reply to allowlisted chat -> 200
    r_ok = client.post("/api/channels/telegram/reply", json={"chat_id": "111", "text": "Logged!", "approved": True})
    assert r_ok.status_code == 200 and r_ok.json()["sent"] is True


def test_symlink_storage_rejected(tmp_path: Path) -> None:
    target = tmp_path / "real.json"
    target.write_text("{}", encoding="utf-8")
    (tmp_path / "channels_bridge.json").symlink_to(target)
    with pytest.raises(ValueError, match="symbolic link"):
        service.load_state(tmp_path)
