"""Batch 3 (P2) regression tests for A2A peer auth_env_var restrictions."""

from __future__ import annotations

from pathlib import Path

import pytest

from core import a2a_peer_contracts as pc
from features.a2a import peers as a2a_peers


def test_a2a_rejects_secret_auth_env_vars(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="environment variable"):
        a2a_peers.discover_and_save_peer(tmp_path, pc.A2APeerUpsertRequest(name="peer", base_url="https://peer.example", auth_env_var="REALM_COMPANION_SECRET"))
