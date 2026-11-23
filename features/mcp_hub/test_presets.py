"""Tests for Creator Ecosystem MCP Presets (OpenCut, Concat, Remotion, ComfyUI, Local OS)."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import mcp_presets
from features.mcp_hub import router as mcp_router


def _client(tmp_path: Path, *, local_only: bool = True) -> TestClient:
    app = FastAPI()
    app.include_router(mcp_router.build_router(lambda: tmp_path, lambda: local_only))
    return TestClient(app)


def test_list_and_install_creator_mcp_presets_enforce_tier3_ask(tmp_path: Path) -> None:
    client = _client(tmp_path)
    res = client.get("/api/mcp-hub/presets")
    assert res.status_code == 200
    presets = res.json()["presets"]
    ids = {p["id"] for p in presets}
    assert {"opencut_mcp", "concat_mcp", "remotion_mcp", "comfyui_local", "local_os_notes"}.issubset(ids)
    assert all(p["default_policy"] == "ask" for p in presets)

    add = client.post("/api/mcp-hub/presets/opencut_mcp")
    assert add.status_code == 200
    body = add.json()
    servers = body.get("servers") or body.get("overview", {}).get("servers", [])
    oc = next(s for s in servers if s["id"] == "opencut_mcp")
    assert oc["default_policy"] == "ask" and oc["transport"] == "stdio" and "opencut" in " ".join([oc["command"], *oc["args"]]).lower()

    ov = client.get("/api/mcp-hub")
    assert ov.status_code == 200 and len(ov.json()["creator_presets"]) == len(mcp_presets.CREATOR_MCP_PRESETS)

    missing = client.post("/api/mcp-hub/presets/nonexistent_preset")
    assert missing.status_code == 404
