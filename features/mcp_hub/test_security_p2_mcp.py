"""Batch 3 (P2) regression tests for MCP Hub auth_env_var restrictions and bounded stdio I/O."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from core import agentic_contracts as ac
from features.mcp_hub import service as mcp_service
from features.mcp_hub import stdio_io


def test_mcp_hub_rejects_secret_auth_env_vars_and_caps_stdio(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="environment variable"):
        mcp_service.upsert_server(tmp_path, ac.McpServerUpsertRequest(name="remote", transport="http", url="https://mcp.example/rpc", auth_env_var="OPENAI_API_KEY"))

    proc = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdout.write('A' * 65536)"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, _err = stdio_io.communicate_capped(proc, b"", timeout=5.0, max_stdout=1024, max_stderr=1024)
    assert len(out) == 1024
