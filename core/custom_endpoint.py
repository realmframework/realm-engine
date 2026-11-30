"""Safe URL validation & resolution for Custom OpenAI-Compatible AI Endpoints (LM Studio/vLLM/LiteLLM/Azure)."""

from __future__ import annotations

import ipaddress
import json
import os
from pathlib import Path
from urllib.parse import urlparse

from core.net_security import is_blocked_metadata_host, resolve_pinned_url
from core.policy import load_admin_policy
from core.runtime import data_root, is_loopback_url


def normalize_custom_base(raw: str) -> str:
    """Validate and normalize an http(s) OpenAI-compatible base URL (blocks metadata/non-HTTP schemes)."""
    url = (raw or "").strip().rstrip("/")
    if not url:
        return ""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Custom endpoint URL must be a valid http:// or https:// URL without embedded credentials.")
    host = parsed.hostname.lower().strip("[]")
    if is_blocked_metadata_host(host):
        raise ValueError("Cloud metadata, link-local, or non-routable hosts are blocked.")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
            raise ValueError("Link-local or multicast addresses are blocked.")
    except ValueError as exc:
        if "blocked" in str(exc):
            raise
    return url


def custom_chat_url(raw_base: str) -> str:
    """Build the OpenAI-compatible chat completions URL from a normalized base URL."""
    base = normalize_custom_base(raw_base)
    if not base:
        raise ValueError("Configure a Custom Endpoint URL in Settings → AI & Voice first.")
    low = base.lower()
    if low.endswith("/chat/completions"):
        return base
    if low.endswith("/v1") or "/openai/deployments/" in low or low.endswith("/openai/v1"):
        return f"{base}/chat/completions"
    return f"{base}/v1/chat/completions"


def custom_models_url(raw_base: str) -> str:
    return custom_chat_url(raw_base).replace("/chat/completions", "/models")


def _saved_ws_custom(root: Path) -> tuple[str, str]:
    ws = root / "workspace.json"
    if not ws.is_file() or ws.is_symlink():
        return "", ""
    try:
        raw = json.loads(ws.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "", ""
    if not isinstance(raw, dict):
        return "", ""
    return str(raw.get("custom_base_url") or "").strip(), str(raw.get("custom_model") or "").strip()


def resolve_custom_settings(explicit_base: str = "", explicit_model: str = "", root: Path | None = None) -> tuple[str, str]:
    """Resolve effective (base_url, model) with IT policy > explicit > workspace.json > env precedence."""
    base_root = (root or data_root()).resolve()
    pol = load_admin_policy(base_root)
    ws_base, ws_model = _saved_ws_custom(base_root)
    env_base = os.environ.get("REALM_CUSTOM_BASE_URL", "").strip()
    env_model = os.environ.get("REALM_CUSTOM_MODEL", "").strip()
    eff_base = (pol.custom_base_url if pol.active and pol.custom_base_url else "") or explicit_base.strip() or ws_base or env_base
    eff_model = (pol.custom_model if pol.active and pol.custom_model else "") or explicit_model.strip() or ws_model or env_model
    return eff_base, eff_model


def is_custom_loopback(explicit_base: str = "", root: Path | None = None) -> bool:
    eff_base, _ = resolve_custom_settings(explicit_base=explicit_base, root=root)
    return bool(eff_base and is_loopback_url(eff_base))


def pin_custom_url(url: str) -> tuple[str, dict[str, str], dict[str, object]]:
    """DNS-pin a custom endpoint URL (blocking metadata/link-local targets after DNS resolution)."""
    _, pinned, host_hdr, sni_host = resolve_pinned_url(url, allow_private=True, resolve_dns=True)
    ext: dict[str, object] = {"sni_hostname": sni_host} if pinned.startswith("https://") and sni_host else {}
    return pinned, {"Host": host_hdr}, ext
