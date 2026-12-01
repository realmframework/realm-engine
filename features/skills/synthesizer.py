"""Deterministic offline Skill Creator Wizard & Chat/Workflow-to-Skill converter."""

from __future__ import annotations

import re
from pathlib import Path

from core import agent_personas, skills_store
from core.json_store import area_store_path, load_model_json
from core.pack_contracts import SkillSynthesizeRequest
from core.realm_classes import normalize_realm_class
from core.workflow_contracts import WorkflowDefinition, WorkflowNode, WorkflowState

_STOPWORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "into", "your", "when", "what",
    "have", "will", "should", "could", "would", "about", "using", "make", "create", "build",
    "please", "help", "need", "want", "each", "more", "most", "some", "also", "then", "than",
})


def _extract_keywords(text: str, limit: int = 5) -> list[str]:
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{3,28}", str(text or "").lower())
    out: list[str] = []
    for w in words:
        if w not in _STOPWORDS and w not in out:
            out.append(w)
            if len(out) >= limit:
                break
    return out


def _load_area_workflows(root: Path, area: str) -> list[WorkflowDefinition]:
    if not area:
        return []
    try:
        path = area_store_path(area, "workflows.json", root)
    except ValueError:
        return []
    if not path.is_file() or path.is_symlink():
        return []
    return load_model_json(path, WorkflowState, WorkflowState).workflows


def list_convertible_workflows(root: Path, area: str) -> list[dict[str, object]]:
    return [{"id": w.id, "name": w.name, "description": w.description, "node_count": len(w.nodes)} for w in _load_area_workflows(root, area)[:40]]


def _describe_node(node: WorkflowNode) -> str:
    cfg = node.config
    if node.kind == "vault_search":
        q = str(cfg.get("query") or node.label).strip()
        return f"Search local workspace knowledge for: `{q}` and ground conclusions in retrieved passages."
    if node.kind == "run_agent":
        ag = str(cfg.get("agent_id") or "specialist").strip()
        pr = str(cfg.get("prompt") or node.label).strip()
        return f"Apply `{ag}` specialist lens: {pr}"
    if node.kind == "extract_tasks":
        return f"Extract concrete next actions with clear owners and due dates ({node.label})."
    if node.kind == "generate_slides":
        return f"Structure final output into concise presentation-ready sections ({node.label})."
    if node.kind == "save_guide":
        return f"Produce a clean Markdown guide suitable for saving to the workspace Library ({node.label})."
    if node.kind == "log_impact":
        return f"Summarize measurable outcomes and time/value impact ({node.label})."
    if node.kind == "condition":
        return f"Evaluate branch condition before proceeding: {node.label}."
    return f"Execute step: {node.label}."


def _from_workflow(root: Path, area: str, payload: SkillSynthesizeRequest) -> dict[str, object]:
    wf_id = payload.workflow_id.strip()
    wf = next((w for w in _load_area_workflows(root, area) if w.id == wf_id), None)
    if wf is None:
        raise KeyError(f"Workflow not found: {wf_id}")
    agents_by_id = {a.id: a for a in agent_personas.list_agents(root)}
    inferred_classes: list[str] = [c for c in (normalize_realm_class(x) for x in payload.realm_classes) if c]
    steps: list[str] = []
    for node in wf.nodes:
        if node.kind == "trigger":
            continue
        if node.kind == "run_agent":
            aid = str(node.config.get("agent_id") or "").strip().lower()
            if aid in agents_by_id and agents_by_id[aid].realm_class:
                inferred_classes.append(agents_by_id[aid].realm_class)
        steps.append(f"{len(steps) + 1}. {_describe_node(node)}")
    if not steps:
        steps = [f"1. Follow the `{wf.name}` workflow objective cleanly and return structured Markdown."]
    title = (payload.title.strip() or wf.name)[:80]
    slug = skills_store.slugify_skill(title) or "workflow-skill"
    desc = (wf.description.strip() or f"Converted from workflow '{wf.name}' ({len(steps)} steps).")[:240]
    triggers = list(dict.fromkeys([title.lower(), *_extract_keywords(f"{wf.name} {wf.description}", 4)]))[:6]
    body = f"# {title}\n\n*Converted from REALM Workflow `{wf.name}`.*\n\n## Steps\n" + "\n".join(steps) + "\n\n## Guardrails\n- Cite workspace files accurately and avoid inventing facts.\n- Highlight assumptions or missing inputs explicitly."
    return {
        "slug": slug, "name": title, "description": desc, "triggers": triggers,
        "realm_classes": list(dict.fromkeys(inferred_classes))[:6], "body": body,
    }


def _from_chat(payload: SkillSynthesizeRequest) -> dict[str, object]:
    raw = payload.content.strip()
    if not raw:
        raise ValueError("Provide active chat turns or summary notes to convert into a skill")
    lines = [ln.strip(" -*\t") for ln in raw.splitlines() if ln.strip()]
    title = (payload.title.strip() or (lines[0][:56] if lines else "Chat Workflow"))[:80]
    slug = skills_store.slugify_skill(title) or "chat-skill"
    prompts = [ln.split(":", 1)[-1].strip() for ln in lines if ln.lower().startswith(("user:", "you:", "q:"))]
    points = prompts[:6] if prompts else lines[:6]
    steps = [f"{i}. {p[:220]}" for i, p in enumerate(points, 1)] or ["1. Clarify the user's goal and workspace context."]
    desc = f"Reusable skill distilled from chat: {title}"[:240]
    triggers = list(dict.fromkeys([title.lower()[:40], *_extract_keywords(raw, 4)]))[:6]
    classes = [c for c in (normalize_realm_class(x) for x in payload.realm_classes) if c]
    body = f"# {title}\n\n## Distilled Workflow\n" + "\n".join(steps) + "\n\n## Output Checklist\n- Ground answers in local vault evidence when available.\n- End with concrete next actions or decisions."
    return {
        "slug": slug, "name": title, "description": desc, "triggers": triggers,
        "realm_classes": list(dict.fromkeys(classes))[:6], "body": body,
    }


def _from_brief(payload: SkillSynthesizeRequest) -> dict[str, object]:
    raw = payload.content.strip()
    if not raw:
        raise ValueError("Describe what this skill should accomplish")
    first_sentence = re.split(r"[.!?\n]", raw, maxsplit=1)[0].strip()
    title = (payload.title.strip() or first_sentence[:56] or "Custom Skill")[:80]
    slug = skills_store.slugify_skill(title) or "custom-skill"
    desc = (first_sentence or raw)[:240]
    triggers = list(dict.fromkeys([title.lower()[:40], *_extract_keywords(raw, 5)]))[:6]
    classes = [c for c in (normalize_realm_class(x) for x in payload.realm_classes) if c]
    body = (
        f"# {title}\n\n## Objective\n{raw[:1200]}\n\n## Execution Protocol\n"
        "1. Clarify scope, target audience, and constraints from workspace context.\n"
        "2. Execute the core analysis or drafting steps methodically without fluff.\n"
        "3. Verify claims against local files and flag open risks or missing evidence.\n"
        "4. Deliver a crisp, actionable Markdown result ready to save or share."
    )
    return {
        "slug": slug, "name": title, "description": desc, "triggers": triggers,
        "realm_classes": list(dict.fromkeys(classes))[:6], "body": body,
    }


def synthesize_skill_draft(root: Path, area: str, payload: SkillSynthesizeRequest) -> dict[str, object]:
    if payload.source_kind == "workflow":
        return _from_workflow(root, area, payload)
    if payload.source_kind == "chat":
        return _from_chat(payload)
    return _from_brief(payload)
