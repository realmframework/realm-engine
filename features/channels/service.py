"""Messaging Channels Bridge orchestration: inbox persistence, Autonomy gating & Telegram sync."""

from __future__ import annotations

from pathlib import Path

from core import audit_log, autonomy_rules, policy
from core import channel_contracts as cc
from core import json_store as js
from features.channels import applier, parser, telegram


def _store_path(root: Path) -> Path:
    path = root / "channels_bridge.json"
    if root.is_symlink() or path.is_symlink():
        raise ValueError("Channels Bridge storage cannot be a symbolic link.")
    return path


def load_state(root: Path) -> cc.ChannelBridgeState:
    path = _store_path(root)
    with js.store_lock(path):
        return js.load_model_json(path, cc.ChannelBridgeState, cc.ChannelBridgeState)


def _save_state(root: Path, state: cc.ChannelBridgeState) -> cc.ChannelBridgeState:
    path = _store_path(root)
    with js.store_lock(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        return js.save_model_json(state, path, cc.ChannelBridgeState)


def get_overview(root: Path, *, local_only: bool = True, base_url: str = "http://127.0.0.1:8000") -> dict[str, object]:
    st = load_state(root)
    wh_tok = telegram.ensure_webhook_token(root)
    tg_tok = telegram.get_telegram_token(root)
    pending = sum(1 for i in st.items if i.status == "pending")
    return {
        "local_only": local_only,
        "config": st.config.model_dump(),
        "items": [i.model_dump() for i in st.items],
        "pending_count": pending,
        "webhook_url": f"{base_url.rstrip('/')}/api/channels/webhook",
        "webhook_token_hint": telegram.mask_token(wh_tok),
        "telegram_configured": bool(tg_tok),
        "telegram_token_hint": telegram.mask_token(tg_tok),
    }


def update_config(root: Path, patch: cc.ChannelConfigPatch, *, local_only: bool = True, base_url: str = "http://127.0.0.1:8000") -> dict[str, object]:
    st = load_state(root)
    upd = patch.model_dump(exclude_none=True)
    if "telegram_allowed_chat_ids" in upd:
        upd["telegram_allowed_chat_ids"] = [str(c).strip() for c in (patch.telegram_allowed_chat_ids or []) if str(c).strip()][:32]
    st.config = st.config.model_copy(update=upd)
    _save_state(root, st)
    return get_overview(root, local_only=local_only, base_url=base_url)


def rotate_webhook_token(root: Path, *, local_only: bool = True, base_url: str = "http://127.0.0.1:8000") -> dict[str, object]:
    tok = telegram.ensure_webhook_token(root, rotate=True)
    return {"token": tok, "overview": get_overview(root, local_only=local_only, base_url=base_url)}


def save_telegram_token(root: Path, raw_token: str, *, local_only: bool = True, base_url: str = "http://127.0.0.1:8000") -> dict[str, object]:
    telegram.save_telegram_token(root, raw_token)
    return get_overview(root, local_only=local_only, base_url=base_url)


def ingest_message(
    root: Path, area: str, req: cc.ChannelCaptureRequest, *, local_only: bool = True, base_url: str = "http://127.0.0.1:8000",
    capture_only: bool = False,
) -> dict[str, object]:
    if policy.is_module_policy_disabled("channels_bridge", root):
        raise PermissionError("Channels Bridge is disabled by your organization.")
    parsed = parser.parse_capture_message(req.text)
    item = cc.ChannelCaptureItem(
        id=js.new_id("cap"), channel="companion" if capture_only else req.channel, sender=req.sender.strip()[:80] or "Mobile",
        chat_id=req.chat_id.strip()[:80], raw_text=req.text.strip()[:4000],
        parsed_actions=parsed, status="pending", external_reach=True, created_at=js.utc_now(),
    )
    with js.store_lock(_store_path(root)):
        st = load_state(root)
        if len(st.items) >= 120:
            remove = next((i for i in reversed(st.items) if i.status != "pending"), None)
            if remove is None:
                raise ValueError("Capture inbox is full. Review pending items on the desktop.")
            st.items.remove(remove)
        if st.config.auto_apply_captures and not capture_only and autonomy_rules.check_action_gate(root, "tier_1").get("allowed"):
            item.result_note = applier.apply_capture_item(root, area, item, subfolder=st.config.inbox_subfolder)
            item.status = "applied"
        st.items.insert(0, item)
        _save_state(root, st)
    if capture_only:
        return {"item": {"id": item.id, "status": item.status}}
    return {"item": item.model_dump(), "overview": get_overview(root, local_only=local_only, base_url=base_url)}


def approve_item(root: Path, area: str, item_id: str, *, local_only: bool = True, base_url: str = "http://127.0.0.1:8000") -> dict[str, object]:
    st = load_state(root)
    hit = next((i for i in st.items if i.id == item_id), None)
    if hit is None:
        raise KeyError(f"Unknown capture item: {item_id}")
    if hit.status != "applied":
        hit.result_note = applier.apply_capture_item(root, area, hit, subfolder=st.config.inbox_subfolder)
        hit.status = "applied"
        _save_state(root, st)
    return {"item": hit.model_dump(), "overview": get_overview(root, local_only=local_only, base_url=base_url)}


def dismiss_item(root: Path, item_id: str, *, local_only: bool = True, base_url: str = "http://127.0.0.1:8000") -> dict[str, object]:
    st = load_state(root)
    hit = next((i for i in st.items if i.id == item_id), None)
    if hit is None:
        raise KeyError(f"Unknown capture item: {item_id}")
    hit.status = "dismissed"
    _save_state(root, st)
    return {"item": hit.model_dump(), "overview": get_overview(root, local_only=local_only, base_url=base_url)}


def poll_telegram(root: Path, area: str, *, local_only: bool = True, base_url: str = "http://127.0.0.1:8000") -> dict[str, object]:
    if policy.is_module_policy_disabled("channels_bridge", root):
        raise PermissionError("Channels Bridge is disabled by your organization.")
    st = load_state(root)
    msgs, next_offset = telegram.poll_telegram_updates(
        root, allowed_chat_ids=st.config.telegram_allowed_chat_ids,
        offset=st.config.telegram_last_update_id, local_only=local_only,
    )
    if next_offset != st.config.telegram_last_update_id:
        st.config.telegram_last_update_id = next_offset
        _save_state(root, st)
    added = 0
    for chat_id, sender, text in msgs:
        ingest_message(root, area, cc.ChannelCaptureRequest(text=text, channel="telegram", sender=sender, chat_id=chat_id), local_only=local_only, base_url=base_url)
        added += 1
    return {"received": added, "overview": get_overview(root, local_only=local_only, base_url=base_url)}


def reply_telegram(root: Path, req: cc.TelegramReplyRequest, *, local_only: bool = True) -> dict[str, object]:
    if policy.is_module_policy_disabled("channels_bridge", root):
        raise PermissionError("Channels Bridge is disabled by your organization.")
    if local_only:
        raise PermissionError("Telegram replies are blocked while Local-Only Lock is ON.")
    st = load_state(root)
    gate = autonomy_rules.check_action_gate(root, "tier_3", approved=req.approved)
    if gate.get("needs_approval"):
        return {"needs_approval": True, "gate": gate, "chat_id": req.chat_id, "text": req.text}
    res = telegram.send_telegram_reply(root, req.chat_id, req.text, allowed_chat_ids=st.config.telegram_allowed_chat_ids, local_only=local_only)
    audit_log.record_audit_event(root, "telegram_reply", actor="channels_bridge", external_egress=True, detail=f"Sent Tier 3 reply to chat {req.chat_id}")
    return {"needs_approval": False, **res}
