"""Shared local-privacy admission, workspace TutorConfig builder, and LLM stream text collector."""

from __future__ import annotations

import asyncio
import os
import re
from collections.abc import AsyncIterator, Callable

from fastapi import HTTPException

from core.contracts import ProviderName, TutorConfig, WorkspaceConfig
from core.custom_endpoint import is_custom_loopback, resolve_custom_settings
from core.local_ai_paths import list_installed_builtin_models
from core.net_security import scrub_secrets
from core.policy import is_provider_allowed, load_admin_policy
from core.runtime import is_loopback_url, ollama_base_url

StreamMessagesFn = Callable[..., AsyncIterator[dict[str, object]]]
_SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")
LOCAL_PROVIDERS: frozenset[str] = frozenset({"builtin", "ollama"})


def is_local_policy_satisfied(config: WorkspaceConfig, provider: str | None, model: str | None = None) -> bool:
    """Return True when the provider/model/local host satisfies workspace strict_local_only & policy."""
    eff = (provider or "ollama").strip().lower()
    if not is_provider_allowed(eff):
        return False
    pol = load_admin_policy()
    strict = config.strict_local_only or (pol.active and pol.enforce_local_only)
    if not strict or eff == "builtin":
        return True
    if eff == "custom":
        return is_custom_loopback(config.custom_base_url) or bool(pol.active and pol.allow_custom_endpoint_under_local_lock)
    if eff != "ollama" or "cloud" in (model or "").lower():
        return False
    return is_loopback_url(ollama_base_url()) or os.environ.get("REALM_ALLOW_REMOTE_OLLAMA", "").strip() == "1"


def require_local_policy(config: WorkspaceConfig, provider: str | None, model: str | None = None) -> None:
    """Enforce workspace strict_local_only privacy lock & organization policy, raising HTTP 403 on violation."""
    eff = (provider or "ollama").strip().lower()
    if not is_provider_allowed(eff):
        raise HTTPException(status_code=403, detail=f"Provider '{eff}' is not permitted by your organization policy.")
    pol = load_admin_policy()
    strict = config.strict_local_only or (pol.active and pol.enforce_local_only)
    if not strict or eff == "builtin":
        return
    if eff == "custom":
        if is_custom_loopback(config.custom_base_url) or (pol.active and pol.allow_custom_endpoint_under_local_lock):
            return
        raise HTTPException(status_code=403, detail="Strict Local-Only Lock allows loopback Custom Endpoints (e.g. LM Studio on 127.0.0.1), or disable the lock in Settings for remote gateways.")
    if eff != "ollama" or "cloud" in (model or "").lower():
        raise HTTPException(status_code=403, detail="Strict Local-Only Lock is active. Use Built-in Private AI, a local Ollama model, or disable the lock in Settings.")
    if not is_loopback_url(ollama_base_url()) and os.environ.get("REALM_ALLOW_REMOTE_OLLAMA", "").strip() != "1":
        raise HTTPException(status_code=403, detail="Strict Local-Only Lock blocks non-loopback OLLAMA_HOST targets. Set REALM_ALLOW_REMOTE_OLLAMA=1 to override.")


def build_workspace_tutor_config(
    cfg: WorkspaceConfig,
    provider: ProviderName,
    model: str,
    api_key: str | None = None,
    *,
    temperature: float = 0.2,
) -> TutorConfig:
    """Build a TutorConfig that inherits workspace cloud budget caps, custom endpoint & privacy limits."""
    base_url = ""
    if provider == "custom":
        base_url, fallback_model = resolve_custom_settings(cfg.custom_base_url, cfg.custom_model)
        model = model.strip() or fallback_model
    return TutorConfig(
        provider=provider,
        model=model,
        api_key=(api_key or "").strip() or None,
        base_url=base_url,
        temperature=temperature,
        daily_cloud_request_limit=cfg.daily_cloud_request_limit,
        daily_budget_usd_limit=cfg.daily_budget_usd_limit,
    )


async def collect_stream_text(
    stream_messages: StreamMessagesFn,
    messages: list[dict[str, str]],
    tutor_config: TutorConfig,
    *,
    cancel_check: Callable[[], bool] | None = None,
    max_tokens: int = 2048,
    require_answer: bool = False,
) -> str:
    """Collect assistant text from stream_messages_events using the canonical type='token'/delta contract."""
    chunks: list[str] = []
    async for ev in stream_messages(messages, tutor_config, max_tokens=max_tokens):
        if cancel_check is not None and cancel_check():
            raise asyncio.CancelledError("Stream cancelled")
        if ev.get("type") == "token" and isinstance(ev.get("delta"), str):
            chunks.append(str(ev["delta"]))
        elif require_answer and ev.get("type") == "error":
            raise RuntimeError(scrub_secrets(str(ev.get("detail") or "Model execution failed.")))
    answer = "".join(chunks)
    if require_answer and not answer.strip():
        raise RuntimeError("The model returned no answer.")
    return answer


def is_local_model_call(config: WorkspaceConfig, provider: str | None, model: str | None = None) -> bool:
    """Return True only when execution stays on-device (never external cloud egress)."""
    eff = (provider or "ollama").strip().lower()
    if eff == "builtin":
        return True
    if eff == "custom":
        base, _ = resolve_custom_settings(config.custom_base_url, config.custom_model)
        return is_custom_loopback(base)
    return eff == "ollama" and "cloud" not in (model or "").lower() and is_loopback_url(ollama_base_url())


def resolve_background_provider(
    config: WorkspaceConfig,
    preferred_provider: str = "",
    preferred_model: str = "",
    *,
    allow_cloud: bool = False,
) -> tuple[ProviderName, str]:
    """Choose a local-first AI provider for scheduled background routines & workflows."""
    pref = preferred_provider.strip().lower()
    if pref in {"builtin", "ollama", "custom", "openai", "gemini", "anthropic", "kimi", "deepseek", "xai", "mistral"}:
        if is_local_policy_satisfied(config, pref, preferred_model) and (allow_cloud or is_local_model_call(config, pref, preferred_model)):
            return pref, preferred_model.strip()  # type: ignore[return-value]
    if is_provider_allowed("builtin") and (installed := list_installed_builtin_models()):
        return "builtin", installed[0]
    base, fb_model = resolve_custom_settings(config.custom_base_url, config.custom_model)
    if base and is_custom_loopback(base) and is_provider_allowed("custom"):
        return "custom", fb_model
    if is_local_policy_satisfied(config, "ollama", preferred_model):
        return "ollama", preferred_model.strip()
    raise PermissionError("No local-policy-compliant background AI provider is available.")


def safe_download_filename(raw: str, fallback: str = "realm") -> str:
    """Sanitize a filename segment for safe Content-Disposition headers."""
    cleaned = _SAFE_FILENAME_RE.sub("_", (raw or "").strip()).strip("._-")[:64]
    return cleaned or fallback
