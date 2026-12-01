"""Local-only FastAPI router for REALM Agentic Harness Core (loop, checkpoints, rules, hooks, worktrees)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Callable
from contextlib import suppress
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse

from core import ai_stream, contracts, harness_hooks, secrets, workspace_rules
from core import harness_contracts as hc
from core import json_store as js
from core import sandbox_driver as sd
from core import spec_verifier as sv
from features.agent_harness import checkpoints, engine, tools_exec, worktrees

cleanup_worktrees = worktrees.cleanup_all_worktrees
def _sse(event: str, data: dict[str, object]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def build_router(
    get_root: Callable[[], Path],
    get_config: Callable[[], contracts.WorkspaceConfig],
    set_config: Callable[[contracts.WorkspaceConfig], None],
    save_config: Callable[[contracts.WorkspaceConfig], None],
    resolve_cwd: Callable[[], Path],
    call_tools: engine.CallToolsFn,
    callbacks: dict[str, Callable[..., object]],
    reindex_fn: Callable[[Path], object] | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/harness", tags=["agent_harness"])

    def _safe_reindex(cwd: Path) -> None:
        if reindex_fn is not None:
            with suppress(Exception):
                reindex_fn(cwd)

    @router.get("/status")
    def get_status() -> dict[str, object]:
        root, cfg, cwd = get_root(), get_config(), resolve_cwd()
        area = cfg.knowledge_dir or "knowledge_base"
        rules_info = workspace_rules.inspect_workspace_rules(root, area, trusted_areas=cfg.trusted_rule_areas)
        return {
            "area": area, "cwd": str(cwd), "is_git_repo": worktrees.is_git_repo(cwd),
            "rules": {k: v for k, v in rules_info.items() if k != "content"},
            "presets": [{k: v for k, v in p.items() if k != "argv"} for p in tools_exec.detect_verify_presets(cwd)],
            "checkpoints": checkpoints.list_checkpoints(root, area),
            "hooks": [r.model_dump() for r in harness_hooks.load_hooks(root).rules],
            "sandbox": sd.detect_sandbox_drivers(),
            "specs": sv.summarize_requirements_status(root, area),
            "utility_provider": cfg.utility_provider, "utility_model": cfg.utility_model,
        }

    @router.post("/verify-specs")
    def post_verify_specs(body: hc.HarnessSpecVerifyRequest) -> dict[str, object]:
        root, cfg, cwd = get_root(), get_config(), resolve_cwd()
        area = cfg.knowledge_dir or "knowledge_base"
        items = sv.select_target_requirements(sv.load_area_requirements(root, area), body.req_ids)
        return sv.evaluate_spec_coverage(items, cwd, body.edited_files)

    @router.post("/rules/trust")
    def post_trust_rules(body: hc.HarnessRulesTrustRequest) -> dict[str, object]:
        root, cfg, area = get_root(), get_config(), body.area.strip()
        cur = [a for a in cfg.trusted_rule_areas if a != area] + ([area] if body.trusted else [])
        updated = cfg.model_copy(update={"trusted_rule_areas": cur})
        save_config(updated)
        set_config(updated)
        info = workspace_rules.inspect_workspace_rules(root, area, trusted_areas=updated.trusted_rule_areas)
        return {"ok": True, "rules": {k: v for k, v in info.items() if k != "content"}}

    @router.post("/run/stream")
    async def post_run_stream(body: hc.HarnessRunRequest, x_api_key: str | None = Header(default=None, alias="x-api-key")) -> StreamingResponse:
        root, cfg, cwd = get_root(), get_config(), resolve_cwd()
        area, prov, mod = (cfg.knowledge_dir or "knowledge_base"), (body.provider or "ollama"), (body.model or "")
        ai_stream.require_local_policy(cfg, prov, mod)
        safe_prov: contracts.ProviderName = prov if prov in {"builtin", "ollama", "custom", "kimi", "deepseek", "openai", "gemini", "anthropic", "xai", "mistral"} else "ollama"  # type: ignore[assignment]
        t_cfg = ai_stream.build_workspace_tutor_config(cfg, safe_prov, mod, x_api_key, temperature=0.2)

        async def _gen() -> AsyncIterator[str]:
            async for ev in engine.run_harness_stream(body, root, area, cwd, cfg, t_cfg, call_tools, callbacks, api_key_lookup=lambda p: secrets.get_api_key(p), get_config=get_config):
                yield _sse(str(ev.get("event") or "message"), ev)
                if ev.get("event") == "run_done" and ev.get("edited_files"):
                    _safe_reindex(cwd)

        return StreamingResponse(_gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @router.post("/runs/{run_id}/approve")
    def post_approve(run_id: str, body: hc.HarnessApproveRequest) -> dict[str, object]:
        area = get_config().knowledge_dir or "knowledge_base"
        if not engine.resolve_approval(run_id, body.approved, call_id=body.call_id, token=body.token, area=area):
            raise HTTPException(status_code=404, detail="No matching pending approval for this run.")
        return {"ok": True, "run_id": run_id, "approved": body.approved}
    @router.post("/runs/{run_id}/cancel")
    def post_cancel(run_id: str) -> dict[str, object]:
        return {"ok": engine.cancel_run(run_id), "run_id": run_id}
    @router.get("/checkpoints")
    def get_checkpoints() -> dict[str, object]:
        return {"checkpoints": checkpoints.list_checkpoints(get_root(), get_config().knowledge_dir or "knowledge_base")}
    @router.post("/checkpoints/{cp_id}/rewind")
    def post_rewind(cp_id: str) -> dict[str, object]:
        root, cfg, cwd = get_root(), get_config(), resolve_cwd()
        try:
            res = checkpoints.rewind_checkpoint(root, cfg.knowledge_dir or "knowledge_base", cwd, cp_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        _safe_reindex(cwd)
        return res
    @router.get("/hooks")
    def get_hooks() -> dict[str, object]:
        return {"hooks": [r.model_dump() for r in harness_hooks.load_hooks(get_root()).rules]}
    @router.post("/hooks")
    def post_hook(body: hc.HarnessHookCreate) -> dict[str, object]:
        root = get_root()
        st = harness_hooks.load_hooks(root)
        rule = hc.HarnessHookRule(id=js.new_id("hk"), **body.model_dump())
        saved = harness_hooks.save_hooks(root, st.model_copy(update={"rules": [*st.rules, rule][:64]}))
        return {"rule": rule.model_dump(), "hooks": [r.model_dump() for r in saved.rules]}
    @router.patch("/hooks/{hook_id}")
    def patch_hook(hook_id: str, body: hc.HarnessHookToggle) -> dict[str, object]:
        root = get_root()
        st = harness_hooks.load_hooks(root)
        if not any(r.id == hook_id for r in st.rules):
            raise HTTPException(status_code=404, detail="Hook not found")
        saved = harness_hooks.save_hooks(root, st.model_copy(update={"rules": [r.model_copy(update={"enabled": body.enabled}) if r.id == hook_id else r for r in st.rules]}))
        return {"ok": True, "hooks": [r.model_dump() for r in saved.rules]}
    @router.delete("/hooks/{hook_id}")
    def del_hook(hook_id: str) -> dict[str, object]:
        root = get_root()
        st = harness_hooks.load_hooks(root)
        saved = harness_hooks.save_hooks(root, st.model_copy(update={"rules": [r for r in st.rules if r.id != hook_id or r.builtin]}))
        return {"ok": True, "hooks": [r.model_dump() for r in saved.rules]}
    @router.post("/worktrees/{wt_id}/merge")
    def post_merge_wt(wt_id: str) -> dict[str, object]:
        try:
            res = worktrees.merge_worktree(wt_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        _safe_reindex(resolve_cwd())
        return res
    @router.delete("/worktrees/{wt_id}")
    def del_wt(wt_id: str) -> dict[str, object]:
        return worktrees.discard_worktree(wt_id)
    return router
