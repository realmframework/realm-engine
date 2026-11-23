"""Standard A2A Agent Cards (/.well-known/agent.json), delegation policy & party handoffs."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from core import agent_personas, skills_store
from core import agentic_contracts as ac
from core import json_store as js
from core.agent_presets import AgentPersona
from core.realm_classes import REALM_CLASS_MAP

RunHandoffLlmFn = Callable[[AgentPersona, str, str], str]


def _state_path(root: Path) -> Path:
    folder = root / "ai_forge"
    path = folder / "a2a_state.json"
    if folder.is_symlink() or path.is_symlink():
        raise ValueError("A2A state storage cannot be a symbolic link")
    return path


def load_state(root: Path) -> ac.A2AState:
    path = _state_path(root)
    with js.store_lock(path):
        return js.load_model_json(path, ac.A2AState, ac.A2AState)


def _save_state(root: Path, state: ac.A2AState) -> ac.A2AState:
    path = _state_path(root)
    with js.store_lock(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        return js.save_model_json(state, path, ac.A2AState)


def build_agent_cards(root: Path, base_url: str = "http://127.0.0.1:8000") -> list[ac.A2AAgentCard]:
    agents, skills = agent_personas.list_agents(root), [s for s in skills_store.list_skills(root) if s.enabled]
    base = base_url.rstrip("/")
    cards: list[ac.A2AAgentCard] = []
    for ag in agents:
        cls_spec = REALM_CLASS_MAP.get(ag.realm_class)
        desc = f"{ag.role} — {ag.tagline}" if ag.tagline else ag.role
        if cls_spec is not None:
            desc = f"[{cls_spec.name}: {cls_spec.archetype}] {desc}"
        ag_skills = [
            {"id": s.slug, "name": s.name, "description": s.description or s.name}
            for s in skills if not s.realm_classes or (ag.realm_class and ag.realm_class in s.realm_classes)
        ]
        cards.append(ac.A2AAgentCard(
            id=ag.id, name=ag.name, description=desc[:400], realm_class=ag.realm_class,
            url=f"{base}/api/a2a/delegate",
            capabilities={"streaming": False, "internalPartyDelegation": True, "localFirst": True},
            skills=ag_skills[:40],
        ))
    return cards


def build_well_known_card(root: Path, active_agent_id: str, base_url: str = "http://127.0.0.1:8000") -> dict[str, object]:
    cards = build_agent_cards(root, base_url)
    lead = next((c for c in cards if c.id == active_agent_id), cards[0] if cards else None)
    return {
        "protocolVersion": "0.2",
        "name": lead.name if lead else "REALM Engine",
        "description": lead.description if lead else "Local-first Company of One Agent Party",
        "url": f"{base_url.rstrip('/')}/api/a2a/delegate",
        "capabilities": {"streaming": False, "internalPartyDelegation": True, "localFirst": True},
        "defaultInputModes": ["text/plain", "text/markdown"],
        "defaultOutputModes": ["text/markdown", "application/json"],
        "skills": lead.skills if lead else [],
        "realmParty": [{"id": c.id, "name": c.name, "realm_class": c.realm_class} for c in cards],
    }


def get_a2a_overview(root: Path, active_agent_id: str, base_url: str = "http://127.0.0.1:8000") -> dict[str, object]:
    state, cards = load_state(root), build_agent_cards(root, base_url)
    return {
        "cards": [c.model_dump() for c in cards],
        "rules": [r.model_dump() for r in state.rules],
        "handoffs": [h.model_dump() for h in state.handoffs],
        "well_known_url": "/.well-known/agent.json",
        "well_known_card": build_well_known_card(root, active_agent_id, base_url),
    }


def set_delegation_rule(root: Path, from_agent: str, to_agent: str, allowed: bool, active_agent_id: str = "saga", base_url: str = "http://127.0.0.1:8000") -> dict[str, object]:
    fa, ta = from_agent.strip().lower(), to_agent.strip().lower()
    if not fa or not ta or fa == ta:
        raise ValueError("Choose two distinct agents for a delegation rule")
    path = _state_path(root)
    with js.store_lock(path):
        state = js.load_model_json(path, ac.A2AState, ac.A2AState)
        state.rules = [ac.A2ADelegationRule(from_agent=fa, to_agent=ta, allowed=allowed), *[r for r in state.rules if not (r.from_agent == fa and r.to_agent == ta)]][:200]
        _save_state(root, state)
    return get_a2a_overview(root, active_agent_id, base_url)


def is_delegation_allowed(state: ac.A2AState, from_agent: str, to_agent: str) -> bool:
    rule = next((r for r in state.rules if r.from_agent == from_agent and r.to_agent == to_agent), None)
    return True if rule is None else rule.allowed


def delegate_task(
    root: Path, from_agent: str, to_agent: str, task: str, *,
    area: str = "", mode: ac.HandoffMode = "auto", active_agent_id: str = "saga",
    base_url: str = "http://127.0.0.1:8000", run_llm: RunHandoffLlmFn | None = None,
) -> dict[str, object]:
    fa, ta = from_agent.strip().lower(), to_agent.strip().lower()
    if fa == ta:
        raise ValueError("An agent cannot delegate a task to itself")
    agents = {a.id: a for a in agent_personas.list_agents(root)}
    if fa not in agents:
        raise KeyError(f"Unknown sender agent: {fa}")
    if ta not in agents:
        raise KeyError(f"Unknown receiver agent: {ta}")
    if not is_delegation_allowed(load_state(root), fa, ta):
        raise PermissionError(f"Delegation from '{fa}' to '{ta}' is blocked by A2A policy")

    sender, receiver = agents[fa], agents[ta]
    _, system_prompt = agent_personas.active_persona_prompt(root, ta, area=area, query=task)
    _, matched = skills_store.match_skills(root, query=task, realm_class=receiver.realm_class)
    matched_slugs = [s.slug for s in matched]
    handoff_brief = f"Internal A2A Handoff from {sender.name} ({sender.realm_class or 'specialist'}) to {receiver.name} ({receiver.realm_class or 'specialist'}):\n\n{task.strip()}"
    status: str = "dry_run"
    if mode == "auto" and run_llm is not None:
        try:
            output = run_llm(receiver, system_prompt, handoff_brief).strip()
            status = "completed" if output else "dry_run"
        except (ValueError, RuntimeError, OSError) as exc:
            output = f"[Offline / Dry-Run Fallback — {exc}]\n\nPrepared specialist brief for {receiver.name}:\n{handoff_brief}"
    else:
        cls_lbl = receiver.realm_class.title() if receiver.realm_class else "Specialist"
        sk_line = f"Triggered skills: {', '.join(matched_slugs)}" if matched_slugs else "Triggered skills: none (compact index only)"
        output = f"### A2A Handoff Preview ({sender.name} → {receiver.name} · {cls_lbl})\n- {sk_line}\n- Resolved context size: {len(system_prompt)} chars\n\n**Delegated Brief:**\n{task.strip()}"

    rec = ac.A2AHandoffRecord(
        id=js.new_id("a2a"), from_agent=fa, to_agent=ta, to_class=receiver.realm_class,
        task=task.strip()[:2000], mode=mode, status="completed" if status == "completed" else "dry_run",
        matched_skills=matched_slugs[:16], output=output[:12_000], created_at=js.utc_now(),
    )
    path = _state_path(root)
    with js.store_lock(path):
        cur = js.load_model_json(path, ac.A2AState, ac.A2AState)
        cur.handoffs = [rec, *cur.handoffs][:60]
        _save_state(root, cur)
    return {"handoff": rec.model_dump(), "overview": get_a2a_overview(root, active_agent_id, base_url)}
