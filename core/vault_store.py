"""Local-only 0600 Browser Login Vault with strict exact-origin autofill helpers."""

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from threading import RLock

from pydantic import Field

from core.contracts import StrictModel
from core.db import atomic_write_text, backup_corrupt_file
from core.runtime import data_root
from core.vault_origin import (
    build_autofill_js,
    canonical_origin,
    is_autofill_origin_allowed,
    require_autofill_origin,
)

__all__ = [
    "LoginEntry", "LoginUpsertRequest", "VaultState", "build_autofill_js", "canonical_origin",
    "delete_entry", "get_entry", "is_autofill_origin_allowed", "list_entries",
    "matches_url", "normalize_origin", "require_autofill_origin", "upsert_entry",
]

_LOCK = RLock()


class LoginEntry(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    label: str = Field(..., min_length=1, max_length=100)
    origin: str = Field(..., min_length=1, max_length=320)
    username: str = Field(default="", max_length=200)
    password: str = Field(default="", max_length=400)
    notes: str = Field(default="", max_length=300)
    updated_at: str = Field(default="", max_length=64)


class VaultState(StrictModel):
    schema_version: int = 1
    entries: list[LoginEntry] = Field(default_factory=list, max_length=200)


class LoginUpsertRequest(StrictModel):
    id: str = Field(default="", max_length=48)
    label: str = Field(..., min_length=1, max_length=100)
    origin: str = Field(..., min_length=1, max_length=320)
    username: str = Field(default="", max_length=200)
    password: str = Field(default="", max_length=400)
    notes: str = Field(default="", max_length=300)


def _vault_path() -> Path:
    return data_root() / "login_vault.json"


def normalize_origin(raw: str) -> str:
    return canonical_origin(raw, allow_bare=True)


def matches_url(entry_origin: str, current_url: str) -> bool:
    return is_autofill_origin_allowed(entry_origin, current_url)


def _load_vault() -> VaultState:
    path = _vault_path()
    if path.is_symlink() or path.with_suffix(".json.tmp").is_symlink():
        raise ValueError("Login vault file cannot be a symbolic link.")
    with _LOCK:
        if not path.is_file():
            return VaultState()
        try:
            return VaultState.model_validate(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            backup_corrupt_file(path, mode=0o600)
            return VaultState()


def _save_vault(state: VaultState) -> VaultState:
    path = _vault_path()
    if path.is_symlink() or path.with_suffix(".json.tmp").is_symlink():
        raise ValueError("Login vault file cannot be a symbolic link.")
    with _LOCK:
        atomic_write_text(path, state.model_dump_json(indent=2), mode=0o600)
    return state


def list_entries(current_url: str = "") -> list[dict[str, object]]:
    rows: list[dict[str, object]] = [
        {"id": e.id, "label": e.label, "origin": e.origin, "username": e.username, "has_password": bool(e.password), "notes": e.notes, "updated_at": e.updated_at, "matches_current": matches_url(e.origin, current_url)}
        for e in _load_vault().entries
    ]
    rows.sort(key=lambda r: (0 if r["matches_current"] else 1, str(r["label"]).lower()))
    return rows


def get_entry(entry_id: str) -> LoginEntry:
    hit = next((e for e in _load_vault().entries if e.id == entry_id), None)
    if hit is None:
        raise KeyError("Saved login not found.")
    return hit


def upsert_entry(req: LoginUpsertRequest) -> tuple[dict[str, object], list[dict[str, object]]]:
    norm = canonical_origin(req.origin, allow_bare=True)
    if not norm:
        raise ValueError("Enter a valid http:// or https:// site origin without embedded credentials.")
    with _LOCK:
        st = _load_vault()
        eid = req.id.strip() or f"lgn_{uuid.uuid4().hex[:8]}"
        existing = next((e for e in st.entries if e.id == eid), None)
        item = LoginEntry(
            id=eid, label=req.label.strip(), origin=norm, username=req.username.strip(),
            password=req.password if req.password else (existing.password if existing else ""),
            notes=req.notes.strip(), updated_at=datetime.now(UTC).isoformat(timespec="seconds"),
        )
        st.entries = [item if e.id == eid else e for e in st.entries]
        if not any(e.id == eid for e in st.entries):
            st.entries.append(item)
        _save_vault(st)
        return {"id": item.id, "label": item.label, "origin": item.origin, "username": item.username}, list_entries(item.origin)


def delete_entry(entry_id: str, current_url: str = "") -> list[dict[str, object]]:
    with _LOCK:
        st = _load_vault()
        st.entries = [e for e in st.entries if e.id != entry_id]
        _save_vault(st)
        return list_entries(current_url)
