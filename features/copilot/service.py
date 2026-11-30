"""Pure Copilot prompt assembly, live context grounding, and strict action proposal parsing."""

from __future__ import annotations

import difflib
import json
import re
from uuid import uuid4

from core import copilot_contracts as cc
from core import theme_catalog
from features.copilot.prompts import (
    build_copilot_messages as build_copilot_messages,
)
from features.copilot.prompts import (
    context_block as context_block,
)

ACTION_TAG_OPEN = "<copilot_action>"
_ACTION_RE = re.compile(r"<copilot_action>\s*(\{[\s\S]*?\})\s*</copilot_action>", re.IGNORECASE)
_VALID_KINDS = frozenset({"update_document", "create_note", "create_task", "update_task", "create_event", "create_goal", "upsert_agent", "upsert_workflow"})
_VALID_NODES = frozenset({"trigger", "vault_search", "run_agent", "condition", "extract_tasks", "generate_slides", "save_guide", "log_impact"})
_VALID_PALETTES = frozenset(theme_catalog.BUILTIN_THEME_MAP)


def _doc_diff(before: str, after: str) -> tuple[str, str]:
    b, a = before.splitlines(), after.splitlines()
    ops = difflib.SequenceMatcher(None, b, a).get_opcodes()
    rem = [ln for tag, i1, i2, _, _ in ops if tag in {"replace", "delete"} for ln in b[i1:i2]]
    add = [ln for tag, _, _, j1, j2 in ops if tag in {"replace", "insert"} for ln in a[j1:j2]]
    return "\n".join(rem)[:3500], "\n".join(add)[:3500]
def _norm_doc(payload: dict[str, object], ctx: cc.CopilotContext) -> tuple[dict[str, object], str, str] | None:
    doc_id = str(payload.get("doc_id") or ctx.doc_id).strip()
    if ctx.doc_readonly or not doc_id or doc_id != ctx.doc_id:
        return None
    base, find_t, repl_t = ctx.doc_content, str(payload.get("find_text") or ""), str(payload.get("replace_text") or "")
    append_t, full_c = str(payload.get("append_text") or "").strip(), str(payload.get("content") or "")
    if find_t and base and find_t in base:
        return {"doc_id": doc_id, "content": base.replace(find_t, repl_t, 1)}, find_t[:3500], repl_t[:3500]
    if append_t:
        sep = "\n\n" if base.strip() else ""
        return {"doc_id": doc_id, "content": base.rstrip() + sep + append_t + "\n"}, "", append_t[:3500]
    if full_c.strip():
        nxt = full_c.rstrip() + "\n"
        return {"doc_id": doc_id, "content": nxt}, *_doc_diff(base, nxt)
    return None


def _norm_workflow(payload: dict[str, object]) -> dict[str, object] | None:
    name, raw_nodes = str(payload.get("name") or "").strip()[:140], payload.get("nodes")
    if not name or not isinstance(raw_nodes, list) or not raw_nodes:
        return None
    nodes: list[dict[str, object]] = []
    for i, item in enumerate(raw_nodes[:24]):
        if not isinstance(item, dict):
            continue
        k = str(item.get("kind") or "run_agent")
        nid = re.sub(r"[^a-zA-Z0-9_-]", "", str(item.get("id") or f"n{i + 1}"))[:32] or f"n{i + 1}"
        cfg = {str(ck): cv for ck, cv in (item.get("config") or {}).items() if isinstance(cv, (str, int, float, bool))} if isinstance(item.get("config"), dict) else {}
        nodes.append({"id": nid, "kind": k if k in _VALID_NODES else "run_agent", "label": str(item.get("label") or k)[:120], "x": float(item.get("x") or (40 + i * 250)), "y": float(item.get("y") or 120), "config": cfg})
    if not nodes:
        return None
    ids, raw_e_obj = {str(n["id"]) for n in nodes}, payload.get("edges")
    raw_e: list[object] = raw_e_obj if isinstance(raw_e_obj, list) else []
    edges = [
        {"id": f"e{i + 1}", "source": str(e.get("source")), "target": str(e.get("target")), "branch": str(e.get("branch")) if str(e.get("branch")) in {"default", "true", "false"} else "default"}
        for i, e in enumerate(raw_e[:40]) if isinstance(e, dict) and str(e.get("source")) in ids and str(e.get("target")) in ids and e.get("source") != e.get("target")
    ]
    if not edges and len(nodes) > 1:
        edges = [{"id": f"e{i + 1}", "source": str(nodes[i]["id"]), "target": str(nodes[i + 1]["id"]), "branch": "default"} for i in range(len(nodes) - 1)]
    trig, raw_sched = str(payload.get("trigger_kind") or "manual"), payload.get("schedule_minutes")
    sched = int(raw_sched) if isinstance(raw_sched, (int, float)) else 0
    return {"workflow_id": str(payload.get("workflow_id") or "").strip(), "name": name, "description": str(payload.get("description") or "")[:600], "trigger_kind": trig if trig in {"manual", "schedule"} else "manual", "schedule_minutes": sched, "nodes": nodes, "edges": edges}


def _norm_action(parsed: dict[str, object], ctx: cc.CopilotContext) -> cc.CopilotActionProposal | None:
    kind, raw_p = str(parsed.get("kind") or "").strip(), parsed.get("payload")
    if kind not in _VALID_KINDS or not isinstance(raw_p, dict):
        return None
    diff_b, diff_a, clean = "", "", dict(raw_p)
    if kind == "update_document":
        if (res := _norm_doc(raw_p, ctx)) is None:
            return None
        clean, diff_b, diff_a = res
    elif kind == "upsert_agent":
        if not str(raw_p.get("name") or "").strip():
            return None
        pal = str(raw_p.get("palette") or "realm").strip().lower()
        clean["palette"] = pal if pal in _VALID_PALETTES else "realm"
    elif kind == "upsert_workflow":
        if (wf := _norm_workflow(raw_p)) is None:
            return None
        clean = wf
    elif kind in {"create_note", "create_task", "create_event", "create_goal"} and not str(raw_p.get("title") or "").strip():
        return None
    elif kind == "update_task" and not str(raw_p.get("task_id") or "").strip():
        return None
    if kind == "create_event" and str(clean.get("kind") or "") not in {"event", "focus", "milestone", "deadline"}:
        clean["kind"] = "event"
    if kind in {"create_task", "update_task"} and clean.get("priority") and str(clean["priority"]) not in {"low", "medium", "high", "urgent"}:
        clean["priority"] = "medium"
    tk: cc.CopilotActionKind = kind  # type: ignore[assignment]
    return cc.CopilotActionProposal(id=f"act_{uuid4().hex[:8]}", kind=tk, title=str(parsed.get("title") or kind.replace("_", " ").title()).strip()[:160], summary=str(parsed.get("summary") or "").strip()[:400], payload=clean, diff_before=diff_b, diff_after=diff_a)


def parse_copilot_response(raw: str, ctx: cc.CopilotContext, *, allow_actions: bool = True) -> tuple[str, list[cc.CopilotActionProposal]]:
    """Extract clean Markdown prose and validated Copilot action proposals from raw LLM output."""
    actions: list[cc.CopilotActionProposal] = []
    if allow_actions:
        for match in _ACTION_RE.finditer(raw):
            try:
                parsed = json.loads(match.group(1))
            except ValueError:
                continue
            if isinstance(parsed, dict) and (prop := _norm_action(parsed, ctx)) is not None:
                actions.append(prop)
    visible = _ACTION_RE.sub("", raw)
    if ACTION_TAG_OPEN in visible.lower():
        visible = visible[: visible.lower().find(ACTION_TAG_OPEN)]
    return visible.strip(), actions
