"""Shared thread-safe Briefing Inbox publisher (DRY across Heartbeat, Routines & Workflows)."""

from __future__ import annotations

from pathlib import Path

from core import json_store as js
from core import living_memory as lm
from core.memory_contracts import BriefingItem, BriefingSeverity
from core.module_contracts import RealmClass

MAX_BRIEFINGS = 60


def push_briefing(
    root: Path,
    *,
    title: str,
    summary: str,
    realm_class: RealmClass = "cleric",
    severity: BriefingSeverity = "info",
    dedupe_key: str = "",
    action_kind: str = "",
    action_label: str = "",
    action_payload: str = "",
    secondary_action_kind: str = "",
    secondary_action_label: str = "",
) -> BriefingItem | None:
    """Append a deduped Briefing card into Living Memory state; returns None if deduped."""
    item = BriefingItem(
        id=js.new_id("brf"),
        dedupe_key=dedupe_key[:120],
        realm_class=realm_class,
        severity=severity,
        title=title.strip()[:140] or "Briefing update",
        summary=summary.strip()[:500] or "Review details.",
        action_kind=action_kind[:40],
        action_label=action_label[:60],
        action_payload=action_payload[:160],
        secondary_action_kind=secondary_action_kind[:40],
        secondary_action_label=secondary_action_label[:60],
        created_at=js.utc_now(),
    )
    with js.store_lock(lm.state_path(root)):
        state = lm.load_memory_state(root)
        if item.dedupe_key and any(b.dedupe_key == item.dedupe_key and not b.dismissed for b in state.briefings):
            return None
        next_list = [item, *state.briefings][:MAX_BRIEFINGS]
        lm.save_memory_state(root, state.model_copy(update={"briefings": next_list}))
    return item
