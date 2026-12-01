"""Batch 3 (P2) regression tests for Public Mode SQLite fail-closed resilience & selection path normalization."""

from __future__ import annotations

import os
import sqlite3
import stat
from pathlib import Path

import pytest
from fastapi import HTTPException

from core import contracts, public_quota_store
from features.ui import public_rate_limit, selection


def test_public_sqlite_runtime_error_fails_closed_and_wal_is_0600(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_path = tmp_path / "quota.sqlite3"
    limiter = public_rate_limit.create_sqlite_limiter(db_path)
    if os.name != "nt":
        assert stat.S_IMODE(db_path.stat().st_mode) == 0o600
        for suf in ("-wal", "-shm"):
            sib = Path(f"{db_path}{suf}")
            if sib.exists():
                assert stat.S_IMODE(sib.stat().st_mode) == 0o600

    monkeypatch.setattr(public_quota_store, "reserve", lambda *_a, **_kw: (_ for _ in ()).throw(sqlite3.OperationalError("disk full")))
    denied = limiter("203.0.113.5", 0.01)
    assert denied is not None and "unavailable" in denied.lower()


def test_selection_normalizes_windows_backslashes() -> None:
    cfg = contracts.WorkspaceConfig(knowledge_dir="kb", excluded_subfolders={"kb": ["private/secrets"]})
    assert selection.is_excluded(r"private\secrets\nested", ["private/secrets"]) is True
    assert selection.is_excluded(r"public\notes", ["private/secrets"]) is False
    with pytest.raises(HTTPException):
        selection.assert_guide_not_excluded(cfg, "kb", r"private\secrets\note.md")
