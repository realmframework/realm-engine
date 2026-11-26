"""Node execution handlers for all 8 native local workflow node kinds."""

import asyncio
import threading
from collections.abc import Callable
from pathlib import Path

from core import autonomy_rules
from core.agent_personas import active_persona_prompt
from core.ai_stream import (
    StreamMessagesFn,
    collect_stream_text,
    is_local_model_call,
    is_local_policy_satisfied,
)
from core.contracts import TutorConfig, WorkspaceConfig
from core.runtime import data_root
from core.workflow_contracts import WorkflowNode
from features.workflows import extra_nodes

CloudGuardFn = Callable[[str, str, str], None]


def render_template(raw: str, user_input: str, prev_output: str) -> str:
    return raw.replace("{{input}}", user_input).replace("{{prev}}", prev_output)


def _agent_system_prompt(agent_id: str, cfg: WorkspaceConfig, query: str, is_local: bool, root: Path | None) -> tuple[str, str]:
    agent, prompt = active_persona_prompt(root or data_root(), agent_id, cfg.agent_name, area=cfg.knowledge_dir, query=query, is_local_model=is_local)
    return agent.name, prompt


def _fallback_agent_text(agent_name: str, prompt: str, prev_output: str) -> str:
    base = (prev_output or prompt).strip()
    lines = [ln.strip() for ln in base.splitlines() if ln.strip()][:8]
    summary = "\n".join(f"- {ln[:180]}" for ln in lines) or "- Ready for review."
    return f"## {agent_name} Summary (Offline Draft)\n\n{summary}"


async def _run_agent_node(
    node: WorkflowNode,
    user_input: str,
    prev_output: str,
    cfg: WorkspaceConfig,
    tutor_cfg: TutorConfig,
    api_key: str | None,
    cancel_ev: threading.Event,
    stream_messages: StreamMessagesFn | None,
    cloud_guard: CloudGuardFn | None,
    root: Path | None,
) -> tuple[str, str]:
    if not is_local_policy_satisfied(cfg, tutor_cfg.provider, tutor_cfg.model):
        raise ValueError(f"Local-Only Privacy Lock blocks '{tutor_cfg.provider}/{tutor_cfg.model}'.")
    agent_id = str(node.config.get("agent_id") or "saga")
    tmpl = str(node.config.get("prompt") or "Summarize and highlight key next steps:\n\n{{prev}}")
    user_msg = render_template(tmpl, user_input, prev_output or user_input).strip()
    agent_name, sys_prompt = _agent_system_prompt(agent_id, cfg, user_msg, is_local_model_call(cfg, tutor_cfg.provider, tutor_cfg.model), root)
    if cloud_guard is not None:
        cloud_guard(tutor_cfg.provider, tutor_cfg.model, sys_prompt + "\n" + user_msg)
    if stream_messages is None:
        return _fallback_agent_text(agent_name, user_msg, prev_output), f"Agent: {agent_name} (offline)"
    eff_cfg = tutor_cfg.model_copy(update={"api_key": api_key}) if api_key and not tutor_cfg.api_key else tutor_cfg
    messages = [{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_msg}]
    try:
        raw = await collect_stream_text(stream_messages, messages, eff_cfg, cancel_check=cancel_ev.is_set)
    except asyncio.CancelledError:
        raise
    except Exception:
        return _fallback_agent_text(agent_name, user_msg, prev_output), f"Agent: {agent_name} (offline fallback)"
    text = raw.strip() or _fallback_agent_text(agent_name, user_msg, prev_output)
    return text, f"Agent: {agent_name} ({eff_cfg.model})"


def check_node_autonomy(node: WorkflowNode, root: Path | None, approved: bool = False) -> dict[str, object] | None:
    """Return an autonomy gate dict when a workflow node requires Player approval, else None."""
    tier = autonomy_rules.workflow_node_tier(node.kind)
    if tier is None:
        return None
    gate = autonomy_rules.check_action_gate(root or data_root(), tier, agent_id=str(node.config.get("agent_id") or ""), approved=approved)
    if node.kind == "mcp_tool" and not approved:
        gate.update(allowed=False, needs_approval=True, reason="An MCP workflow action requires explicit approval.")
    return gate if gate.get("needs_approval") else None


def evaluate_condition(node: WorkflowNode, text: str) -> bool:
    needle = str(node.config.get("contains") or "").strip().lower()
    mode = str(node.config.get("mode") or "contains").strip().lower()
    hay = text.lower()
    if mode == "not_empty":
        return bool(hay.strip())
    if mode == "not_contains":
        return bool(needle) and needle not in hay
    return bool(needle) and needle in hay


async def execute_node(
    node: WorkflowNode,
    user_input: str,
    prev_output: str,
    cfg: WorkspaceConfig,
    tutor_cfg: TutorConfig,
    api_key: str | None,
    cancel_ev: threading.Event,
    callbacks: dict[str, object],
    root: Path | None,
) -> tuple[str, str, bool | None]:
    """Execute one node, offloading sync I/O callbacks off the event loop."""
    kind = node.kind
    if kind == "trigger":
        seed = user_input.strip() or str(node.config.get("default_input") or "Workspace overview")
        return seed, f"Trigger: {node.config.get('trigger_kind', 'manual')}", None
    if kind == "vault_search":
        q = render_template(str(node.config.get("query") or "{{input}}"), user_input, prev_output).strip() or "overview"
        top_k = max(1, min(12, int(node.config.get("top_k") or 5)))
        fn = callbacks.get("vault_search")
        text = await asyncio.to_thread(fn, q, top_k) if callable(fn) else f"Search query: {q}"
        return str(text), f"Vault search ({top_k} passages)", None
    if kind == "run_agent":
        sm, cg = callbacks.get("stream_messages"), callbacks.get("cloud_guard")
        out, note = await _run_agent_node(
            node, user_input, prev_output, cfg, tutor_cfg, api_key, cancel_ev,
            sm if callable(sm) else None, cg if callable(cg) else None, root,  # type: ignore[arg-type]
        )
        return out, note, None
    if kind == "condition":
        passed = evaluate_condition(node, prev_output or user_input)
        return prev_output or user_input, f"Condition -> {'TRUE' if passed else 'FALSE'}", passed
    if kind == "extract_tasks":
        fn, pid = callbacks.get("extract_tasks"), str(node.config.get("project_id") or "")
        count = int(await asyncio.to_thread(fn, prev_output or user_input, pid)) if callable(fn) else 0  # type: ignore[arg-type]
        return prev_output or user_input, f"Added {count} task(s) to Kanban Board", None
    if kind == "generate_slides":
        fn = callbacks.get("generate_slides")
        title = render_template(str(node.config.get("title") or "Workflow Presentation"), user_input, prev_output).strip()[:120]
        fmt = "pdf" if str(node.config.get("output_format") or "pptx").lower() == "pdf" else "pptx"
        saved = str(await asyncio.to_thread(fn, title, prev_output or user_input, fmt)) if callable(fn) else f"slides.{fmt}"
        return prev_output or user_input, f"Saved deck: {saved}", None
    if kind == "save_guide":
        fn = callbacks.get("save_guide")
        title = render_template(str(node.config.get("title") or "Workflow Output"), user_input, prev_output).strip()[:120]
        sub = str(node.config.get("subfolder") or "workflows").strip()
        saved = str(await asyncio.to_thread(fn, title, prev_output or user_input, sub)) if callable(fn) else f"{title}.md"
        return prev_output or user_input, f"Saved document: {saved}", None
    if kind in {"web_pilot_read", "social_atomize", "mcp_tool", "decision"}:
        return await extra_nodes.execute_extra_node(node, user_input, prev_output, cfg, callbacks, root)
    fn = callbacks.get("log_impact")
    tag = str(node.config.get("outcome_tag") or "milestone")
    what = render_template(str(node.config.get("what_done") or "{{input}}"), user_input, prev_output).strip() or node.label
    saved = str(await asyncio.to_thread(fn, what[:400], (prev_output or user_input)[:1200], tag)) if callable(fn) else "logged"
    return prev_output or user_input, f"Impact entry: {saved}", None
