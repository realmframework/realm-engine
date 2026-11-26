"""FastAPI SSE streaming router for the Right Sidebar Context-Aware REALM Copilot."""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import cast

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import StreamingResponse

from core import autonomy, autonomy_rules, browser_tools, model_routing
from core.agent_personas import active_persona_prompt, get_agent
from core.ai_stream import (
    StreamMessagesFn,
    build_workspace_tutor_config,
    is_local_model_call,
    require_local_policy,
)
from core.contracts import ProviderName, WorkspaceConfig
from core.copilot_contracts import CopilotChatRequest
from core.output_formats import build_format_instruction, resolve_answer_format
from features.copilot import service


def _sse(event: str, data: dict[str, object]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _assert_copilot_scope(cfg: WorkspaceConfig, request: Request, body: CopilotChatRequest) -> None:
    expected = request.headers.get("x-knowledge-area")
    if expected is not None and expected != cfg.knowledge_dir:
        raise HTTPException(status_code=409, detail="Knowledge area changed. Refresh before continuing.")
    for raw_id in (body.context.doc_id, *(f.doc_id for f in body.context.extra_files)):
        if not raw_id:
            continue
        area, local = raw_id.split("::", 1) if "::" in raw_id else (cfg.knowledge_dir, raw_id)
        excluded = {p.strip("/").casefold() for p in cfg.excluded_subfolders.get(area, []) if p.strip("/")}
        rel = local.strip("/").casefold()
        if any(rel == ex or rel.startswith(ex + "/") for ex in excluded):
            raise HTTPException(status_code=403, detail="Excluded folder content cannot be sent to Copilot.")


def build_router(
    get_config: Callable[[], WorkspaceConfig],
    stream_messages: StreamMessagesFn,
    get_data_root: Callable[[], Path] | None = None,
    call_tools: browser_tools.CallToolsFn | None = None,
    browser_bridge: browser_tools.BrowserBridge | None = None,
) -> APIRouter:
    router = APIRouter()

    @router.post("/api/copilot/chat/stream")
    async def copilot_chat_stream(
        request: Request,
        body: CopilotChatRequest,
        x_api_key: str | None = Header(default=None, alias="x-api-key"),
    ) -> StreamingResponse:
        cfg = get_config()
        _assert_copilot_scope(cfg, request, body)
        root = get_data_root() if get_data_root is not None else Path.cwd()
        api_key = x_api_key or body.api_key
        base_ag = await asyncio.to_thread(get_agent, root, body.agent_id or cfg.active_agent, saga_name_override=cfg.agent_name)
        eff_prov, eff_model, eff_key, is_pinned, _notice = await asyncio.to_thread(
            model_routing.resolve_agent_model, base_ag, cfg, body.provider, body.model, api_key
        )
        require_local_policy(cfg, eff_prov, eff_model)
        agent, persona_instr = await asyncio.to_thread(
            active_persona_prompt, root, base_ag.id, cfg.agent_name, area=cfg.knowledge_dir, query=body.messages[-1].content, is_local_model=is_local_model_call(cfg, eff_prov, eff_model)
        )
        fmt = await asyncio.to_thread(resolve_answer_format, root, body.format_id, agent.default_format, cfg.default_answer_format)
        fmt_instr = build_format_instruction(fmt) if fmt else ""
        eff_temp = max(0.0, min(1.0, float(agent.temperature)))
        eff_provider = cast(ProviderName, eff_prov)
        tcfg = build_workspace_tutor_config(cfg, eff_provider, eff_model, eff_key, temperature=eff_temp)
        use_browser = call_tools is not None and browser_tools.should_use_browser_tools(body.messages[-1].content, browser_bridge)
        prompt_msgs = service.build_copilot_messages(body, cfg.language, agent.name, persona_instr, fmt_instr, include_context=not use_browser)
        aut_state = await asyncio.to_thread(autonomy.load_autonomy_state, root)
        run_meta: dict[str, object] = {
            "agent_id": agent.id, "agent_name": agent.name, "autonomy_ceiling": autonomy.effective_ceiling(aut_state, agent.id),
            "provider": eff_prov, "model": eff_model or tcfg.model, "model_pinned": is_pinned,
            "format_id": fmt.id if fmt else "", "format_name": fmt.name if fmt else "",
        }

        async def _gen() -> AsyncIterator[str]:
            raw_buf, emitted_len, in_action = "", 0, False
            started, thinking_chars, tool_steps = time.monotonic(), 0, 0
            prompt_chars = sum(len(str(m.get("content") or "")) for m in prompt_msgs)
            try:
                await asyncio.to_thread(model_routing.maybe_unload_previous_ollama, eff_prov, eff_model or "")
                yield _sse("meta", run_meta)
                ev_stream = (
                    browser_tools.run_browser_tool_loop(prompt_msgs, tcfg, call_tools, browser_bridge, temperature=eff_temp, workspace_context=service.context_block(body.context))
                    if (use_browser and call_tools is not None and browser_bridge is not None)
                    else stream_messages(prompt_msgs, tcfg, temperature=eff_temp, max_tokens=2200)
                )
                async for ev in ev_stream:
                    if await request.is_disconnected():
                        return
                    ev_type = str(ev.get("type") or "")
                    if ev_type == "error":
                        yield _sse("error", {"detail": str(ev.get("detail") or "Copilot provider error")})
                        return
                    if ev_type == "browser_sync":
                        tool_steps += 1
                        yield _sse("browser_sync", {k: v for k, v in ev.items() if k != "type"})
                    elif ev_type == "thinking" and ev.get("delta"):
                        thinking_chars += len(str(ev["delta"]))
                        yield _sse("thinking", {"delta": str(ev["delta"])})
                    elif ev_type == "token" and ev.get("delta"):
                        raw_buf += str(ev["delta"])
                        if not in_action:
                            tail = raw_buf[emitted_len:]
                            pos = tail.lower().find(service.ACTION_TAG_OPEN)
                            if pos >= 0:
                                if pos > 0:
                                    yield _sse("token", {"delta": tail[:pos]})
                                emitted_len += pos
                                in_action = True
                            else:
                                safe_end = max(emitted_len, len(raw_buf) - len(service.ACTION_TAG_OPEN))
                                if safe_end > emitted_len:
                                    yield _sse("token", {"delta": raw_buf[emitted_len:safe_end]})
                                    emitted_len = safe_end
                if not in_action and emitted_len < len(raw_buf):
                    yield _sse("token", {"delta": raw_buf[emitted_len:]})
                reply, raw_actions = service.parse_copilot_response(raw_buf, body.context)
                actions = []
                for act in raw_actions:
                    tier = autonomy_rules.copilot_action_tier(act.kind)
                    gate = autonomy.evaluate_action(aut_state, tier, agent_id=agent.id)
                    review_document = act.kind == "update_document"
                    reason = "Review the proposed edit before applying changes to your document." if review_document else str(gate["reason"])
                    actions.append(act.model_copy(update={"action_tier": tier, "needs_approval": review_document or bool(gate["needs_approval"]), "autonomy_reason": reason[:240]}))
                telemetry = {
                    "model": str(run_meta.get("model") or ""), "provider": eff_prov, "agent_name": agent.name,
                    "prompt_tokens": max(1, prompt_chars // 4), "completion_tokens": max(1, (len(raw_buf) + thinking_chars) // 4),
                    "duration_ms": int((time.monotonic() - started) * 1000), "browser_steps": tool_steps,
                }
                yield _sse("done", {"reply": reply, "actions": [a.model_dump() for a in actions], "meta": run_meta, "telemetry": telemetry})
            except Exception as exc:
                yield _sse("error", {"detail": str(exc) or "Copilot request failed"})

        return StreamingResponse(_gen(), media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})

    return router
