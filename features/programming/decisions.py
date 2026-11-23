"""Official REALM Framework v2.0 DECISIONS/ ledger (append-only Markdown files, never deleted)."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path

from core.db import atomic_write_text
from core.programming_contracts import (
    DecisionCreateRequest,
    ProgrammingState,
    RealmDecision,
)

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def _slug(text: str) -> str:
    return _SLUG_RE.sub("-", text.strip().lower()).strip("-")[:48] or "decision"


def decisions_dir(root: Path, area: str) -> Path:
    safe_area = (area or "knowledge_base").strip()
    if not safe_area or "/" in safe_area or "\\" in safe_area or safe_area in {".", ".."}:
        raise ValueError("Invalid workspace area name.")
    area_dir = root / safe_area
    if area_dir.is_symlink():
        raise ValueError("Workspace area cannot be a symbolic link.")
    dec_dir = area_dir / "DECISIONS"
    if dec_dir.is_symlink():
        raise ValueError("DECISIONS directory cannot be a symbolic link.")
    return dec_dir


def render_decision_md(dec: RealmDecision) -> str:
    """Render official REALM v2.0 4-part decision file readable by humans and RAG."""
    lines = [
        "---",
        f"id: {dec.id}",
        f"date: {dec.date}",
        f"subject: \"{dec.subject.replace(chr(34), chr(39))}\"",
        f"status: {dec.status}",
    ]
    if dec.supersedes_id:
        lines.append(f"supersedes: {dec.supersedes_id}")
    if dec.superseded_by:
        lines.append(f"superseded_by: {dec.superseded_by}")
    lines += [
        "---",
        "",
        f"# {dec.id} — {dec.subject}",
        "",
        "## What Was Decided",
        dec.what_decided,
        "",
        "## What It Rests On",
        dec.rests_on,
        "",
        "## What Would Reverse It",
        dec.reverses_if,
        "",
        "## When to Look Again",
        dec.review_date or "At next Saga / Season Review",
        "",
    ]
    return "\n".join(lines)


def create_or_supersede_decision(root: Path, area: str, state: ProgrammingState, req: DecisionCreateRequest) -> RealmDecision:
    """Append a new decision to DECISIONS/; reversals link back & mark prior decision superseded."""
    now = datetime.now(UTC)
    today = now.strftime("%Y-%m-%d")
    did = f"DEC-{state.next_dec_seq:03d}"
    sup_id = req.supersedes_id.strip().upper()
    if sup_id and not any(d.id == sup_id for d in state.decisions):
        raise KeyError(f"Decision to supersede not found: {sup_id}")

    fname = f"{today}-{did.lower()}-{_slug(req.subject)}.md"
    dec = RealmDecision(
        id=did, date=today, subject=req.subject.strip(), what_decided=req.what_decided.strip(),
        rests_on=req.rests_on.strip(), reverses_if=req.reverses_if.strip(),
        review_date=req.review_date.strip(), status="active", supersedes_id=sup_id,
        file_name=fname, created_at=now.isoformat().replace("+00:00", "Z"),
    )
    folder = decisions_dir(root, area)
    folder.mkdir(parents=True, exist_ok=True)

    updated: list[RealmDecision] = []
    for old in state.decisions:
        if sup_id and old.id == sup_id:
            marked = old.model_copy(update={"status": "superseded", "superseded_by": did})
            updated.append(marked)
            if marked.file_name:
                target = folder / marked.file_name
                if not target.is_symlink():
                    atomic_write_text(target, render_decision_md(marked))
        else:
            updated.append(old)

    target_new = folder / fname
    if target_new.is_symlink():
        raise ValueError("Decision target path cannot be a symbolic link.")
    atomic_write_text(target_new, render_decision_md(dec))
    state.next_dec_seq += 1
    state.decisions = [dec, *updated][:300]
    return dec
