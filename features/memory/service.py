"""Pure-function Living Memory management, daily capture, and human-in-the-loop curation."""

from __future__ import annotations

import re
from pathlib import Path

from core import living_memory as lm
from core.json_store import new_id, store_lock, today_iso, utc_now
from core.memory_contracts import (
    HeartbeatConfigPatch,
    MemoryConfigPatch,
    MemoryProposal,
    MemoryTarget,
)

_CURATE_RE = re.compile(
    r"^(?:[-*]\s*(?:\[!\]\s*)?)?(remember|preference|prefer|decision|goal|rule|always|never|fact|important)\s*:\s*(.+)$",
    re.IGNORECASE,
)
_USER_KEYWORDS = frozenset({"preference", "prefer", "always", "never", "rule"})


def _recent_daily_dates(root: Path) -> list[str]:
    ddir = lm.memory_root(root) / "daily"
    if not ddir.is_dir() or ddir.is_symlink():
        return []
    return sorted((p.stem for p in ddir.iterdir() if p.is_file() and not p.is_symlink() and p.suffix == ".md"), reverse=True)[:14]


def get_companion_briefings(root: Path) -> dict[str, object]:
    entries = [b for b in lm.load_memory_state(root).briefings if not b.dismissed][:12]
    return {"briefings": [b.model_dump(include={"title", "summary"}) for b in entries]}

def get_memory_overview(root: Path, area: str = "") -> dict[str, object]:
    """Return current USER.md, workspace MEMORY.md, today's daily log, proposals & briefings."""
    state, today = lm.load_memory_state(root), today_iso()
    pending = [p.model_dump() for p in state.proposals if p.status == "pending"]
    active_briefings = [b.model_dump() for b in state.briefings if not b.dismissed]
    unread = sum(1 for b in state.briefings if not b.dismissed and not b.read)
    return {
        "area": area or "knowledge_base",
        "memory_dir": str(lm.memory_root(root)),
        "user_md": lm.read_md_safe(lm.user_memory_path(root)),
        "workspace_md": lm.read_md_safe(lm.workspace_memory_path(root, area)) if area else "",
        "today_date": today,
        "today_md": lm.read_md_safe(lm.daily_log_path(root, today)),
        "recent_daily_dates": _recent_daily_dates(root),
        "config": state.config.model_dump(),
        "heartbeat": state.heartbeat.model_dump(),
        "proposals": pending,
        "briefings": active_briefings,
        "pending_proposals_count": len(pending),
        "unread_briefings_count": unread,
        "badge_count": unread + len(pending),
    }


def save_user_memory(root: Path, content: str, area: str = "") -> dict[str, object]:
    lm.write_md_safe(lm.user_memory_path(root), content)
    return get_memory_overview(root, area)


def save_workspace_memory(root: Path, area: str, content: str) -> dict[str, object]:
    lm.write_md_safe(lm.workspace_memory_path(root, area), content)
    return get_memory_overview(root, area)


def append_daily_entry(root: Path, entry: str, area: str = "") -> dict[str, object]:
    today, clean = today_iso(), str(entry or "").strip()
    if not clean:
        raise ValueError("Daily note entry cannot be empty")
    bullet = clean if clean.startswith(("-", "*")) else f"- {clean}"
    lm.append_line_md(lm.daily_log_path(root, today), bullet, heading=f"# Daily Log — {today}")
    return get_memory_overview(root, area)


def _norm_key(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().casefold())


def create_proposal(root: Path, target: MemoryTarget, text: str, area: str = "", source: str = "manual") -> dict[str, object]:
    clean = re.sub(r"\s+", " ", str(text or "").strip())[:500]
    if not clean:
        raise ValueError("Proposal text cannot be empty")
    with store_lock(lm.state_path(root)):
        state, key = lm.load_memory_state(root), _norm_key(clean)
        existing_doc = lm.read_md_safe(lm.user_memory_path(root) if target == "user" else lm.workspace_memory_path(root, area))
        if key in _norm_key(existing_doc) or any(p.status == "pending" and p.target == target and _norm_key(p.text) == key for p in state.proposals):
            return get_memory_overview(root, area)
        prop = MemoryProposal(id=new_id("memp"), target=target, area=area or "knowledge_base", text=clean, source=source[:120], created_at=utc_now())
        state.proposals = [prop, *state.proposals][:60]
        lm.save_memory_state(root, state)
    return get_memory_overview(root, area)


def decide_proposal(root: Path, proposal_id: str, *, approve: bool, area: str = "") -> dict[str, object]:
    with store_lock(lm.state_path(root)):
        state = lm.load_memory_state(root)
        target_prop = next((p for p in state.proposals if p.id == proposal_id), None)
        if target_prop is None:
            raise KeyError(f"Unknown memory proposal: {proposal_id}")
        if target_prop.status == "pending":
            if approve:
                dest_area = target_prop.area or area or "knowledge_base"
                dest = lm.user_memory_path(root) if target_prop.target == "user" else lm.workspace_memory_path(root, dest_area)
                heading = "# User Profile & Preferences" if target_prop.target == "user" else f"# Workspace Memory — {dest_area}"
                lm.append_line_md(dest, f"- [{today_iso()}] {target_prop.text}", heading=heading)
                target_prop.status = "approved"
            else:
                target_prop.status = "dismissed"
            lm.save_memory_state(root, state)
    return get_memory_overview(root, area)


def curate_from_daily_logs(root: Path, area: str = "") -> tuple[int, dict[str, object]]:
    """Zero-token deterministic curation pass scanning recent daily logs for promotable facts."""
    added = 0
    for day in _recent_daily_dates(root)[:5]:
        for line in lm.read_md_safe(lm.daily_log_path(root, day)).splitlines():
            m = _CURATE_RE.match(line.strip())
            if not m or len(m.group(2).strip()) < 4:
                continue
            kw, body = m.group(1).lower(), m.group(2).strip()
            target: MemoryTarget = "user" if kw in _USER_KEYWORDS else "workspace"
            before = sum(1 for p in lm.load_memory_state(root).proposals if p.status == "pending")
            create_proposal(root, target, body, area=area, source=f"daily/{day}.md ({kw})")
            if sum(1 for p in lm.load_memory_state(root).proposals if p.status == "pending") > before:
                added += 1
    return added, get_memory_overview(root, area)


def update_memory_config(root: Path, patch: MemoryConfigPatch, area: str = "") -> dict[str, object]:
    with store_lock(lm.state_path(root)):
        state = lm.load_memory_state(root)
        if updates := patch.model_dump(exclude_none=True):
            state.config = state.config.model_copy(update=updates)
            lm.save_memory_state(root, state)
    return get_memory_overview(root, area)


def update_heartbeat_config(root: Path, patch: HeartbeatConfigPatch, area: str = "") -> dict[str, object]:
    with store_lock(lm.state_path(root)):
        state = lm.load_memory_state(root)
        if updates := patch.model_dump(exclude_none=True):
            state.heartbeat = state.heartbeat.model_copy(update=updates)
            lm.save_memory_state(root, state)
    return get_memory_overview(root, area)
