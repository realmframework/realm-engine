"""Execution fields that must remain unchanged across MCP review and dispatch."""

from core.agentic_contracts import McpServerConfig


def execution_target(server: McpServerConfig) -> dict[str, object]:
    if server.transport == "http":
        return {"transport": "http", "url": server.url, "credential_variable": server.auth_env_var}
    return {"transport": "stdio", "command": server.command, "arguments": list(server.args)}
