"""Curated local Creator & App MCP Connector Presets (OpenCut, Concat, Remotion, ComfyUI)."""

from __future__ import annotations

from core.agentic_contracts import McpServerUpsertRequest

CREATOR_MCP_PRESETS: tuple[dict[str, object], ...] = (
    {
        "id": "opencut_mcp",
        "name": "OpenCut Video Editor (MCP)",
        "category": "video",
        "tagline": "Local open-source CapCut alternative with timeline & batch render MCP.",
        "install_hint": "Install OpenCut locally (github.com/OpenCut-app/OpenCut) and start its MCP server.",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@opencut/mcp-server"],
        "url": "",
        "default_policy": "ask",
    },
    {
        "id": "concat_mcp",
        "name": "Concat Local Video & Captions (MCP)",
        "category": "video",
        "tagline": "Offline auto-captions, voice isolation, background removal & cuts.",
        "install_hint": "Install Concat locally (github.com/jub0t/Concat) and enable its local MCP bridge.",
        "transport": "stdio",
        "command": "concat-mcp",
        "args": [],
        "url": "",
        "default_policy": "ask",
    },
    {
        "id": "remotion_mcp",
        "name": "Remotion Programmatic Video (MCP)",
        "category": "video",
        "tagline": "Code-driven React Reels, motion graphics, and branded audiograms.",
        "install_hint": "Run inside a local Remotion workspace (remotion.dev) with Node.js installed.",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@remotion/mcp"],
        "url": "",
        "default_policy": "ask",
    },
    {
        "id": "comfyui_local",
        "name": "ComfyUI Local Image Studio (Loopback)",
        "category": "image",
        "tagline": "Local Flux / Stable Diffusion social visuals on 127.0.0.1:8188.",
        "install_hint": "Start ComfyUI locally with its MCP/HTTP endpoint on http://127.0.0.1:8188/mcp.",
        "transport": "http",
        "command": "",
        "args": [],
        "url": "http://127.0.0.1:8188/mcp",
        "default_policy": "ask",
    },
    {
        "id": "local_os_notes",
        "name": "Local Productivity App Bridge (MCP)",
        "category": "apps",
        "tagline": "Safe Tier 3-gated stdio template for local notes, calendar, or GitHub tools.",
        "install_hint": "Update command/args after adding to point at your preferred local MCP server.",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", "."],
        "url": "",
        "default_policy": "ask",
    },
)


def list_creator_presets() -> list[dict[str, object]]:
    return [dict(item) for item in CREATOR_MCP_PRESETS]


def build_preset_request(preset_id: str) -> McpServerUpsertRequest | None:
    found = next((p for p in CREATOR_MCP_PRESETS if p["id"] == preset_id), None)
    if found is None:
        return None
    return McpServerUpsertRequest.model_validate({
        "id": found["id"],
        "name": found["name"],
        "transport": found["transport"],
        "command": found["command"],
        "args": found["args"],
        "url": found["url"],
        "default_policy": "ask",
        "enabled": True,
    })
