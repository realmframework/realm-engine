"""Local-only FastAPI router for the guarded MCP Client Hub."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException

from core import mcp_presets, policy
from core.agentic_contracts import (
    McpImportJsonRequest,
    McpServerUpsertRequest,
    McpToolCallRequest,
    McpToolPolicyPatch,
)
from features.mcp_hub import service


def build_router(get_root: Callable[[], Path], is_local_only: Callable[[], bool]) -> APIRouter:
    router = APIRouter(prefix="/api/mcp-hub", tags=["mcp-hub"], dependencies=[policy.module_access("ai_engineering", get_root)])

    @router.get("")
    def get_hub() -> dict[str, object]:
        try:
            return service.get_hub_overview(get_root(), local_only=is_local_only())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/presets")
    def get_presets() -> dict[str, object]:
        return {"presets": mcp_presets.list_creator_presets()}

    @router.post("/presets/{preset_id}")
    def post_preset(preset_id: str) -> dict[str, object]:
        req = mcp_presets.build_preset_request(preset_id)
        if req is None:
            raise HTTPException(status_code=404, detail="Creator MCP preset not found")
        try:
            return service.upsert_server(get_root(), req, local_only=is_local_only())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/servers")
    def post_server(payload: McpServerUpsertRequest) -> dict[str, object]:
        try:
            return service.upsert_server(get_root(), payload, local_only=is_local_only())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/import-json")
    def post_import(payload: McpImportJsonRequest) -> dict[str, object]:
        try:
            return service.import_mcp_json(get_root(), payload.raw_json, local_only=is_local_only())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/servers/{server_id}")
    def delete_server(server_id: str) -> dict[str, object]:
        try:
            return service.delete_server(get_root(), server_id, local_only=is_local_only())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/servers/{server_id}/test")
    def post_test(server_id: str) -> dict[str, object]:
        try:
            return service.test_server(get_root(), server_id, local_only=is_local_only())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/servers/{server_id}/policy")
    def patch_policy(server_id: str, payload: McpToolPolicyPatch) -> dict[str, object]:
        try:
            return service.set_tool_policy(get_root(), server_id, payload.tool_name, payload.policy, local_only=is_local_only())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/servers/{server_id}/call")
    def post_call(server_id: str, payload: McpToolCallRequest) -> dict[str, object]:
        try:
            return service.invoke_tool_guarded(
                get_root(), server_id, payload.tool_name, payload.arguments,
                approved=payload.approved, local_only=is_local_only(), agent_id=payload.agent_id,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
