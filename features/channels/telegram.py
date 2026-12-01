"""Owner-only (0600) channel secrets & SSRF-pinned opt-in Telegram Bot long-poll/reply bridge."""

from __future__ import annotations

import hmac
import json
import os
import secrets as py_secrets
from pathlib import Path

import httpx

from core.db import atomic_write_text
from core.http_body import request_capped
from core.json_store import store_lock
from core.net_security import resolve_pinned_url, scrub_secrets

_TG_HOST_BASE = "https://api.telegram.org"


def _secrets_path(root: Path) -> Path:
    path = root / ".channels_secrets.json"
    if root.is_symlink() or path.is_symlink():
        raise ValueError("Channel secrets storage cannot be a symbolic link.")
    return path


def _read_secrets(root: Path) -> dict[str, str]:
    path = _secrets_path(root)
    with store_lock(path):
        if not path.is_file():
            return {}
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return {str(k): str(v).strip() for k, v in raw.items() if isinstance(v, str) and v.strip()} if isinstance(raw, dict) else {}


def _write_secrets(root: Path, data: dict[str, str]) -> None:
    path = _secrets_path(root)
    with store_lock(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(path, json.dumps(data, indent=2), mode=0o600)


def mask_token(tok: str) -> str:
    return f"…{tok[-4:]}" if len(tok) >= 10 else ("configured" if tok else "")


def ensure_webhook_token(root: Path, *, rotate: bool = False) -> str:
    env_tok = os.environ.get("REALM_CHANNELS_WEBHOOK_TOKEN", "").strip()
    if env_tok and not rotate:
        return env_tok
    cur = _read_secrets(root)
    if not rotate and cur.get("webhook_token"):
        return cur["webhook_token"]
    tok = "rlm_" + py_secrets.token_urlsafe(24)
    cur["webhook_token"] = tok
    _write_secrets(root, cur)
    return tok


def verify_webhook_token(root: Path, provided: str) -> bool:
    expected = ensure_webhook_token(root, rotate=False)
    clean = provided.strip()
    if clean.lower().startswith("bearer "):
        clean = clean[7:].strip()
    return bool(expected and clean and hmac.compare_digest(expected, clean))


def get_telegram_token(root: Path) -> str:
    return _read_secrets(root).get("telegram_bot_token") or os.environ.get("REALM_TELEGRAM_BOT_TOKEN", "").strip()


def save_telegram_token(root: Path, token: str) -> str:
    cur = _read_secrets(root)
    clean = token.strip()
    if clean:
        cur["telegram_bot_token"] = clean
    else:
        cur.pop("telegram_bot_token", None)
    _write_secrets(root, cur)
    return mask_token(clean)


def _tg_call(token: str, method: str, payload: dict[str, object], *, timeout: float = 10.0) -> dict[str, object]:
    url = f"{_TG_HOST_BASE}/bot{token}/{method}"
    _, pinned, host_hdr, sni_host = resolve_pinned_url(url, allow_private=False, allowed_ports=frozenset({443}), resolve_dns=True)
    ext = {"sni_hostname": sni_host} if sni_host else {}
    with httpx.Client(timeout=timeout, follow_redirects=False, trust_env=False) as client:
        resp = request_capped(client, "POST", pinned, limit=1_048_576, headers={"Host": host_hdr, "Content-Type": "application/json"}, json=payload, extensions=ext)
        if resp.status_code >= 400:
            raise RuntimeError(f"Telegram API error (HTTP {resp.status_code})")
        body = resp.json()
        if not isinstance(body, dict) or not body.get("ok"):
            raise RuntimeError(scrub_secrets(str(body.get("description") if isinstance(body, dict) else "Telegram call failed"))[:200])
        return body


def poll_telegram_updates(root: Path, *, allowed_chat_ids: list[str], offset: int = 0, local_only: bool = True) -> tuple[list[tuple[str, str, str]], int]:
    if local_only:
        raise PermissionError("Telegram polling is blocked while Local-Only Lock is ON.")
    token = get_telegram_token(root)
    if not token:
        raise ValueError("Save your Telegram Bot Token first.")
    allowed = {c.strip() for c in allowed_chat_ids if c.strip()}
    if not allowed:
        raise ValueError("Add at least one Allowed Chat ID before polling Telegram (fail-closed privacy guard).")
    body = _tg_call(token, "getUpdates", {"offset": offset + 1 if offset else 0, "limit": 25, "timeout": 0})
    raw_updates = body.get("result")
    updates = raw_updates if isinstance(raw_updates, list) else []
    max_id = offset
    messages: list[tuple[str, str, str]] = []
    for item in updates:
        if not isinstance(item, dict):
            continue
        uid = int(item.get("update_id") or 0)
        max_id = max(max_id, uid)
        msg = item.get("message")
        if not isinstance(msg, dict):
            continue
        chat = msg.get("chat")
        chat_id = str(chat.get("id") if isinstance(chat, dict) else "").strip()
        txt = str(msg.get("text") or "").strip()
        if not chat_id or not txt or chat_id not in allowed:
            continue
        sender_obj = msg.get("from")
        sender = str((sender_obj.get("first_name") or sender_obj.get("username") or "Telegram") if isinstance(sender_obj, dict) else "Telegram")[:60]
        messages.append((chat_id, sender, txt[:4000]))
    return messages, max_id


def send_telegram_reply(root: Path, chat_id: str, text: str, *, allowed_chat_ids: list[str], local_only: bool = True) -> dict[str, object]:
    if local_only:
        raise PermissionError("Telegram replies are blocked while Local-Only Lock is ON.")
    token = get_telegram_token(root)
    if not token:
        raise ValueError("Save your Telegram Bot Token first.")
    allowed = {c.strip() for c in allowed_chat_ids if c.strip()}
    if chat_id.strip() not in allowed:
        raise PermissionError("Refused: target Telegram chat ID is not in your Allowed Chat IDs list.")
    _tg_call(token, "sendMessage", {"chat_id": chat_id.strip(), "text": text.strip()[:2000]})
    return {"sent": True, "chat_id": chat_id.strip()}
