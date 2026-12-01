"""Batch 3 (P2) regression tests for companion transport, fail-closed policy, atomic backups & contracts."""

from __future__ import annotations

import asyncio
import json
import os
import stat
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from core import (
    autonomy_rules,
    companion_tokens,
    companion_transport,
    contracts,
    custom_endpoint,
    db,
    linked_vaults,
    policy,
    subprocess_utils,
)


def test_companion_asgi_closes_websockets_and_tags_http() -> None:
    seen_scope: dict[str, Any] = {}
    sent: list[dict[str, Any]] = []

    async def inner(scope: Any, _receive: Any, _send: Any) -> None:
        seen_scope.update(scope)

    async def send(msg: dict[str, Any]) -> None:
        sent.append(msg)

    wrapped = companion_transport.companion_only_asgi(inner)
    asyncio.run(wrapped({"type": "websocket", "path": "/ws"}, lambda: None, send))  # type: ignore[arg-type]
    assert sent == [{"type": "websocket.close", "code": 1008}] and not seen_scope

    asyncio.run(wrapped({"type": "http", "path": "/api/companion/status"}, lambda: None, send))  # type: ignore[arg-type]
    assert seen_scope.get("realm_companion_listener") is True


def test_verify_pairing_token_rejects_non_ascii_and_accepts_valid(tmp_path: Path) -> None:
    sec = companion_tokens.load_or_create_secrets(tmp_path)
    assert companion_tokens.verify_pairing_token(tmp_path, "töken-unicode-🔒") is False
    assert companion_tokens.verify_pairing_token(tmp_path, sec["pairing_token"]) is True


def test_load_admin_policy_fails_closed_on_corrupt_or_symlink_policy(tmp_path: Path) -> None:
    # Absent -> inactive (normal user)
    assert policy.load_admin_policy(tmp_path).active is False

    # Corrupt JSON -> fail closed
    pol = tmp_path / "policy.json"
    pol.write_text("{not valid json", encoding="utf-8")
    locked = policy.load_admin_policy(tmp_path)
    assert locked.active is True and locked.enforce_local_only is True and locked.max_autonomy_ceiling == "review_all" and locked.disable_scheduled_routines is True

    # Invalid Pydantic field type -> fail closed
    pol.write_text(json.dumps({"enforce_local_only": "yes-not-bool"}), encoding="utf-8")
    assert policy.load_admin_policy(tmp_path).enforce_local_only is True

    # Symlink policy.json -> fail closed
    if os.name != "nt":
        target = tmp_path / "real.json"
        target.write_text(json.dumps({"enforce_local_only": False}), encoding="utf-8")
        pol.unlink()
        pol.symlink_to(target)
        assert policy.load_admin_policy(tmp_path).enforce_local_only is True


def test_backup_corrupt_file_preserves_0600_atomically(tmp_path: Path) -> None:
    secret_file = tmp_path / "secrets.json"
    db.atomic_write_text(secret_file, '{"broken": ', mode=0o600)
    backup = db.backup_corrupt_file(secret_file, mode=0o600)
    assert backup is not None and backup.is_file()
    if os.name != "nt":
        assert stat.S_IMODE(backup.stat().st_mode) == 0o600


def test_disallowed_auth_env_vars_and_decision_tier_and_theme_cap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for blocked in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "REALM_COMPANION_SECRET", "REALM_LOCAL_API_TOKEN", "GITHUB_TOKEN", "AWS_SECRET_ACCESS_KEY"):
        assert subprocess_utils.is_disallowed_auth_env_var(blocked) is True
    assert subprocess_utils.is_disallowed_auth_env_var("MY_MCP_SERVICE_TOKEN") is False
    assert autonomy_rules.workflow_node_tier("decision") == "tier_2"

    # Custom themes bounded to 64
    themes = [contracts.SavedTheme(id=f"t{i}", name=f"Theme {i}", accent="#22d3ee", glow="#0ea5e9") for i in range(65)]
    with pytest.raises(ValidationError):
        contracts.WorkspaceConfig(custom_themes=themes)
    assert len(contracts.WorkspaceConfig(custom_themes=themes[:64]).custom_themes) == 64

    # Custom endpoint DNS pinning blocks metadata resolution
    monkeypatch.setattr("socket.getaddrinfo", lambda *_a, **_kw: [(2, 1, 6, "", ("169.254.169.254", 443))])
    with pytest.raises(ValueError):
        custom_endpoint.pin_custom_url("https://evil-rebind.example/v1/chat/completions")

    # Linked vault unlink removes .routines.json & .social_studio.json caches
    data_dir = tmp_path / "realm_data"
    ext = tmp_path / "external_notes"
    data_dir.mkdir()
    ext.mkdir()
    slug, _ = linked_vaults.link_folder(ext, data_dir)
    cache_dir = data_dir / linked_vaults.CACHE_DIR
    cache_dir.mkdir(exist_ok=True)
    for suf in (".routines.json", ".social_studio.json"):
        (cache_dir / f"{slug}{suf}").write_text("{}", encoding="utf-8")
    assert linked_vaults.unlink_folder(slug, data_dir) is True
    assert not (cache_dir / f"{slug}.routines.json").exists()
    assert not (cache_dir / f"{slug}.social_studio.json").exists()
