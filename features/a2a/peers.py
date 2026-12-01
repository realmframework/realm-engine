"""Opt-in SSRF-pinned external A2A peer discovery (/.well-known/agent.json) & Tier 3 guarded calls."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from core import a2a_peer_contracts as pc
from core import audit_log, autonomy_rules
from core import json_store as js
from core.http_body import request_capped
from core.net_security import resolve_pinned_url, scrub_secrets
from core.subprocess_utils import is_disallowed_auth_env_var

_ENV_RE = re.compile(r"^[A-Z_][A-Z0-9_]{0,63}$")
_SLUG_RE = re.compile(r"[^a-z0-9_-]+")
_ALLOWED_PORTS = frozenset({80, 443, 8080, 8443})


def _state_path(root: Path) -> Path:
    folder, path = root / "ai_forge", root / "ai_forge" / "a2a_peers.json"
    if folder.is_symlink() or path.is_symlink():
        raise ValueError("A2A peers storage cannot be a symbolic link")
    return path


def _load(root: Path) -> pc.A2APeersState:
    p = _state_path(root)
    with js.store_lock(p):
        return js.load_model_json(p, pc.A2APeersState, pc.A2APeersState)


def _save(root: Path, st: pc.A2APeersState) -> pc.A2APeersState:
    p = _state_path(root)
    with js.store_lock(p):
        p.parent.mkdir(parents=True, exist_ok=True)
        return js.save_model_json(st, p, pc.A2APeersState)


def _headers(host_hdr: str, auth_env_var: str) -> dict[str, str]:
    hdrs = {"Accept": "application/json", "Content-Type": "application/json", "Host": host_hdr}
    ev = auth_env_var.strip()
    if ev and not is_disallowed_auth_env_var(ev) and _ENV_RE.fullmatch(ev) and (tok := os.environ.get(ev, "").strip()):
        hdrs["Authorization"] = f"Bearer {tok}"
    return hdrs

def _pinned_request(method: str, raw_url: str, *, auth_env_var: str = "", body: dict[str, object] | None = None, timeout: float = 10.0) -> dict[str, object]:
    if is_disallowed_auth_env_var(auth_env_var):
        raise ValueError("This environment variable cannot be used for external peer authentication.")
    if auth_env_var and urlsplit(raw_url).scheme != "https":
        raise ValueError("Authenticated A2A peers must use HTTPS.")
    _, pinned, host_hdr, sni_host = resolve_pinned_url(raw_url, allow_private=False, allowed_ports=_ALLOWED_PORTS, resolve_dns=True)
    ext = {"sni_hostname": sni_host} if pinned.startswith("https://") and sni_host else {}
    with httpx.Client(timeout=timeout, follow_redirects=False, trust_env=False) as client:
        resp = request_capped(client, method, pinned, headers=_headers(host_hdr, auth_env_var), json=body, extensions=ext)
        if resp.status_code >= 400:
            raise RuntimeError(f"Remote A2A peer returned HTTP {resp.status_code}")
        data = resp.json()
        return data if isinstance(data, dict) else {"result": data}

def list_peers_overview(root: Path, *, local_only: bool = False) -> dict[str, object]:
    st = _load(root)
    return {"local_only": local_only, "peers": [p.model_dump() for p in st.peers], "calls": [c.model_dump() for c in st.calls]}

def discover_and_save_peer(root: Path, req: pc.A2APeerUpsertRequest, *, local_only: bool = False) -> dict[str, object]:
    if local_only:
        raise PermissionError("External A2A peer discovery is blocked while Local-Only Lock is ON.")
    if is_disallowed_auth_env_var(req.auth_env_var):
        raise ValueError("This environment variable cannot be used for external peer authentication.")
    base = req.base_url.strip().rstrip("/")
    card_url = base if base.endswith("/.well-known/agent.json") else f"{base}/.well-known/agent.json"
    resolve_pinned_url(card_url, allow_private=False, allowed_ports=_ALLOWED_PORTS, resolve_dns=True)
    name, desc, rpc_url, sk_count, err = req.name.strip()[:100], "", base, 0, ""
    try:
        card = _pinned_request("GET", card_url, auth_env_var=req.auth_env_var, timeout=8.0)
        name = (req.name.strip() or str(card.get("name") or "") or base.split("//", 1)[-1].split("/", 1)[0])[:100]
        desc = str(card.get("description") or "")[:400]
        if isinstance(card.get("url"), str) and str(card["url"]).startswith(("http://", "https://")):
            rpc_url = str(card["url"])[:400]
        skills = card.get("skills")
        sk_count = len(skills) if isinstance(skills, list) else 0
    except (ValueError, RuntimeError, OSError, httpx.HTTPError) as exc:
        err = scrub_secrets(str(exc))[:260]
        if not name:
            name = base.split("//", 1)[-1].split("/", 1)[0][:100] or "External Peer"
    pid = _SLUG_RE.sub("-", name.lower()).strip("-_")[:40] or js.new_id("peer")
    peer = pc.A2AExternalPeer(
        id=pid, name=name, base_url=base[:400], rpc_url=rpc_url, description=desc,
        auth_env_var=req.auth_env_var.strip()[:64], skills_count=sk_count, discovered_at=js.utc_now(), last_error=err,
    )
    st = _load(root)
    st.peers = [peer, *[p for p in st.peers if p.id != pid]][:30]
    _save(root, st)
    return {"peer": peer.model_dump(), "ok": not err, "error": err, "overview": list_peers_overview(root, local_only=local_only)}


def delete_peer(root: Path, peer_id: str, *, local_only: bool = False) -> dict[str, object]:
    st = _load(root)
    if not any(p.id == peer_id for p in st.peers):
        raise KeyError(f"Unknown external A2A peer: {peer_id}")
    st.peers = [p for p in st.peers if p.id != peer_id]
    _save(root, st)
    return list_peers_overview(root, local_only=local_only)


def _origin(url: str) -> tuple[str, str | None, int]:
    parts = urlsplit(url)
    return parts.scheme, parts.hostname, parts.port or (443 if parts.scheme == "https" else 80)


def send_peer_task(root: Path, peer_id: str, req: pc.A2APeerSendRequest, *, local_only: bool = False) -> dict[str, object]:
    if local_only:
        raise PermissionError("External A2A peer calls are blocked while Local-Only Lock is ON.")
    st = _load(root)
    peer = next((p for p in st.peers if p.id == peer_id), None)
    if peer is None:
        raise KeyError(f"Unknown external A2A peer: {peer_id}")
    gate = autonomy_rules.check_action_gate(root, "tier_3", agent_id=req.from_agent, approved=req.approved)
    if gate.get("needs_approval"):
        return {"needs_approval": True, "gate": gate, "peer_id": peer.id, "peer_name": peer.name, "task": req.task}
    target = peer.rpc_url or peer.base_url
    rpc_body: dict[str, object] = {
        "jsonrpc": "2.0", "id": js.new_id("t"), "method": "tasks/send",
        "params": {"id": js.new_id("task"), "message": {"role": "user", "parts": [{"type": "text", "text": req.task.strip()}]}},
    }
    status_val: str = "completed"
    try:
        if _origin(target) != _origin(peer.base_url):
            raise ValueError("The peer card advertised a different origin. Configure that origin explicitly before sending a task.")
        res = _pinned_request("POST", target, auth_env_var=peer.auth_env_var, body=rpc_body, timeout=12.0)
        out = scrub_secrets(json.dumps(res.get("result", res), ensure_ascii=False, indent=2))[:12_000]
        audit_log.record_audit_event(root, "external_a2a_send", actor=req.from_agent or "a2a", external_egress=True, detail=f"Sent Tier 3 task to {peer.name}")
    except (ValueError, RuntimeError, OSError, httpx.HTTPError) as exc:
        status_val, out = "error", scrub_secrets(str(exc))[:1000]
    rec = pc.A2APeerCallRecord(
        id=js.new_id("pcall"), peer_id=peer.id, peer_name=peer.name, from_agent=req.from_agent.strip().lower() or "saga",
        task=req.task.strip()[:2000], status="completed" if status_val == "completed" else "error",
        output=out, external_reach=True, created_at=js.utc_now(),
    )
    st = _load(root)
    st.calls = [rec, *st.calls][:60]
    _save(root, st)
    return {"needs_approval": False, "call": rec.model_dump(), "overview": list_peers_overview(root, local_only=local_only)}
