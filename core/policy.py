"""Invisible-unless-present IT/Admin policy lock (policy.json or REALM_POLICY_PATH)."""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from fastapi import Depends, HTTPException
from pydantic import Field

from core.audit_log import record_audit_event
from core.contracts import StrictModel, WorkspaceConfig
from core.runtime import data_root

PolicyCeiling = Literal["review_all", "tier_1_only", "tier_1_2", "tier_1_3_patched"]
_RANK: dict[PolicyCeiling, int] = {"review_all": 0, "tier_1_only": 1, "tier_1_2": 2, "tier_1_3_patched": 3}


class AdminPolicy(StrictModel):
    active: bool = False
    organization_name: str = Field(default="", max_length=120)
    enforce_local_only: bool = False
    disabled_modules: list[str] = Field(default_factory=list, max_length=32)
    max_autonomy_ceiling: PolicyCeiling | None = None
    allowed_providers: list[str] = Field(default_factory=list, max_length=16)
    allow_custom_endpoint_under_local_lock: bool = False
    custom_base_url: str = Field(default="", max_length=255)
    custom_model: str = Field(default="", max_length=120)
    disable_scheduled_routines: bool = False


def _fail_closed_policy() -> AdminPolicy:
    return AdminPolicy(
        active=True,
        organization_name="Policy Lock (Invalid policy.json)",
        enforce_local_only=True,
        max_autonomy_ceiling="review_all",
        disable_scheduled_routines=True,
    )


def _policy_candidate(root: Path) -> tuple[Path | None, bool]:
    """Return (candidate_path, explicitly_present_or_configured)."""
    env_p = os.environ.get("REALM_POLICY_PATH", "").strip()
    if env_p:
        return Path(env_p).expanduser(), True
    cand = root / "policy.json"
    return (cand, True) if (cand.exists() or cand.is_symlink()) else (None, False)


def load_admin_policy(root: Path | None = None) -> AdminPolicy:
    """Load optional admin policy; fail closed when an existing policy.json is corrupt or unreadable."""
    base = (root or data_root()).resolve()
    cand, present = _policy_candidate(base)
    if not present or cand is None:
        return AdminPolicy(active=False)
    if cand.is_symlink() or not cand.is_file():
        return _fail_closed_policy()
    try:
        raw = json.loads(cand.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return _fail_closed_policy()
    if not isinstance(raw, dict):
        return _fail_closed_policy()
    cleaned = {k: v for k, v in raw.items() if k in AdminPolicy.model_fields}
    cleaned["active"] = True
    try:
        return AdminPolicy.model_validate(cleaned)
    except ValueError:
        return _fail_closed_policy()


def apply_policy_to_workspace(cfg: WorkspaceConfig, root: Path | None = None) -> WorkspaceConfig:
    """Enforce active admin policy bounds onto a loaded WorkspaceConfig."""
    pol = load_admin_policy(root)
    if not pol.active:
        return cfg
    upd: dict[str, object] = {}
    if pol.enforce_local_only:
        upd["strict_local_only"] = True
        if cfg.run_mode == "cloud":
            upd["run_mode"] = "local"
        upd["web_search_enabled"] = False
    if pol.custom_base_url:
        upd["custom_base_url"] = pol.custom_base_url
    if pol.custom_model:
        upd["custom_model"] = pol.custom_model
    return cfg.model_copy(update=upd) if upd else cfg


def enforce_workspace_update(incoming: WorkspaceConfig, root: Path | None = None) -> WorkspaceConfig:
    """Reject workspace mutations that violate an active admin policy."""
    base = (root or data_root()).resolve()
    pol = load_admin_policy(base)
    if not pol.active:
        return incoming
    if pol.enforce_local_only and not incoming.strict_local_only:
        record_audit_event(base, "policy_block", detail="Blocked attempt to disable Strict Local-Only Lock")
        raise PermissionError("Strict Local-Only Lock is enforced by your organization policy.")
    return apply_policy_to_workspace(incoming, base)


def enforce_autonomy_ceiling(new_ceiling: PolicyCeiling, root: Path | None = None) -> None:
    """Prevent elevating REALM Autonomy above the organization's max_autonomy_ceiling."""
    base = (root or data_root()).resolve()
    pol = load_admin_policy(base)
    if not pol.active or pol.max_autonomy_ceiling is None:
        return
    if _RANK[new_ceiling] > _RANK[pol.max_autonomy_ceiling]:
        record_audit_event(base, "policy_block", detail=f"Blocked Autonomy elevation to {new_ceiling} (max: {pol.max_autonomy_ceiling})")
        raise PermissionError(f"Organization policy caps Autonomy Tier at '{pol.max_autonomy_ceiling}'.")


def is_module_policy_disabled(module_id: str, root: Path | None = None) -> bool:
    pol = load_admin_policy(root)
    return pol.active and module_id in set(pol.disabled_modules)


def module_access(module: str, root: Callable[[], Path] | None = None):
    def require_module() -> None:
        if is_module_policy_disabled(module, root() if root else None):
            raise HTTPException(status_code=403, detail="This module is disabled by your organization policy.")
    return Depends(require_module)


def is_provider_allowed(provider: str, root: Path | None = None) -> bool:
    pol = load_admin_policy(root)
    if not pol.active or not pol.allowed_providers:
        return True
    return provider.strip().lower() in {p.strip().lower() for p in pol.allowed_providers}


def public_policy_summary(root: Path | None = None) -> dict[str, object]:
    """Compact UI metadata; active=False keeps every policy cue hidden for normal users."""
    pol = load_admin_policy(root)
    return {
        "active": pol.active,
        "organization_name": pol.organization_name,
        "enforce_local_only": pol.enforce_local_only,
        "disabled_modules": list(pol.disabled_modules),
        "max_autonomy_ceiling": pol.max_autonomy_ceiling or "",
        "allowed_providers": list(pol.allowed_providers),
        "custom_endpoint_locked": bool(pol.active and pol.custom_base_url),
        "allow_custom_endpoint_under_local_lock": bool(pol.active and pol.allow_custom_endpoint_under_local_lock),
        "disable_scheduled_routines": bool(pol.active and pol.disable_scheduled_routines),
    }
