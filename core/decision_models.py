"""Unified System One Decision Models runner (TypeSafe Jev, OpenAI Luna, Gemini Decisions & Ollama)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import httpx

from core.db import atomic_write_text
from core.runtime import data_root, is_loopback_url, ollama_base_url
from core.secrets import get_api_key, key_status_map

DECISION_PROVIDERS: tuple[str, ...] = ("ollama", "typesafe", "openai", "gemini")
DEFAULT_MODELS: dict[str, str] = {"ollama": "nimble", "typesafe": "jev-latest", "openai": "gpt-6-luna", "gemini": "gemini-decision-1"}
_OLLAMA_DEC_HINTS = ("nimble", "tev1", "d1", "decision", "systemone", "jev")
_TIMEOUT = 15.0


def _cfg_path(root: Path | None = None) -> Path:
    return (root or data_root()) / "decision_config.json"
def load_decision_config(root: Path | None = None) -> dict[str, str]:
    p = _cfg_path(root)
    if p.is_file() and not p.is_symlink():
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                prov = str(raw.get("provider") or "ollama").strip().lower()
                prov = prov if prov in DECISION_PROVIDERS else "ollama"
                model = str(raw.get("model") or DEFAULT_MODELS[prov]).strip()[:120] or DEFAULT_MODELS[prov]
                return {"provider": prov, "model": model}
        except (OSError, ValueError):
            pass
    return {"provider": "ollama", "model": DEFAULT_MODELS["ollama"]}
def save_decision_config(provider: str, model: str = "", root: Path | None = None) -> dict[str, str]:
    prov = provider.strip().lower()
    if prov not in DECISION_PROVIDERS:
        raise ValueError(f"Unsupported decision provider: {provider}")
    cfg = {"provider": prov, "model": model.strip()[:120] or DEFAULT_MODELS[prov]}
    atomic_write_text(_cfg_path(root), json.dumps(cfg, indent=2), mode=0o600)
    return cfg
def discover_ollama_decision_models() -> list[str]:
    url = f"{ollama_base_url()}/api/tags"
    try:
        with httpx.Client(trust_env=not is_loopback_url(url), follow_redirects=False, timeout=1.5) as c:
            res = c.get(url)
        raw = res.json().get("models") if res.status_code == 200 else []
        names = [str(m.get("name") or "") for m in (raw if isinstance(raw, list) else []) if isinstance(m, dict) and m.get("name")]
        return [n for n in names if any(h in n.lower() for h in _OLLAMA_DEC_HINTS)]
    except (httpx.HTTPError, ValueError):
        return []


def decision_status(strict_local_only: bool = True, root: Path | None = None) -> dict[str, object]:
    cfg, keys, ol_models = load_decision_config(root), key_status_map(), discover_ollama_decision_models()
    providers = [
        {"id": "ollama", "name": "Ollama (Local)", "default_model": DEFAULT_MODELS["ollama"], "region": "100% Local", "local": True, "configured": bool(ol_models), "models": ol_models, "install_hint": "ollama pull nimble"},
        {"id": "typesafe", "name": "TypeSafe Jev", "default_model": DEFAULT_MODELS["typesafe"], "region": "Cloud · US", "local": False, "configured": bool(keys.get("typesafe", {}).get("configured")), "models": ["jev-latest"], "install_hint": ""},
        {"id": "openai", "name": "OpenAI Decisions (Luna)", "default_model": DEFAULT_MODELS["openai"], "region": "Cloud · US", "local": False, "configured": bool(keys.get("openai", {}).get("configured")), "models": ["gpt-6-luna"], "install_hint": ""},
        {"id": "gemini", "name": "Gemini Decisions", "default_model": DEFAULT_MODELS["gemini"], "region": "Cloud · US", "local": False, "configured": bool(keys.get("gemini", {}).get("configured")), "models": ["gemini-decision-1"], "install_hint": ""},
    ]
    return {"config": cfg, "strict_local_only": strict_local_only, "providers": providers, "ollama_models": ol_models}


def _build_request(provider: str, model: str, state: str, kind: str, instructions: str, options: list[str], api_key: str) -> tuple[str, dict[str, str], dict[str, Any]]:
    opts = [o.strip() for o in options if o.strip()] or (["low", "medium", "high"] if kind == "score" else ["yes", "no"])
    if provider == "openai":
        q: dict[str, Any] = {"type": "predicate" if kind == "yes_no" else kind, "instructions": instructions}
        if kind == "choice":
            q["choices"] = opts
        elif kind == "score":
            q["levels"] = opts
        return "https://api.openai.com/v1/decisions", {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, {"model": model, "input": state, "questions": {"result": q}}
    if provider == "gemini":
        q = {"type": "noul" if kind == "yes_no" else kind, "instructions": instructions}
        if kind == "choice":
            q["criteria"] = {o: o for o in opts}
        elif kind == "score":
            q["criteria"] = opts
        return "https://generativelanguage.googleapis.com/v1beta/decisions", {"x-goog-api-key": api_key, "Content-Type": "application/json"}, {"model": model, "input": state, "questions": {"result": q}}
    q_type = ("noul" if provider == "typesafe" else "yes_no") if kind == "yes_no" else kind
    q = {"type": q_type, "instructions": instructions}
    if kind == "choice":
        q["criteria"] = {o: o for o in opts}
    elif kind == "score":
        q["criteria"] = opts
    url = "https://api.typesafe.ai/v1/systemone" if provider == "typesafe" else f"{ollama_base_url()}/v1/systemone"
    hdrs = {"Content-Type": "application/json", **({"Authorization": f"Bearer {api_key}"} if provider == "typesafe" else {})}
    return url, hdrs, {"model": model, "state": state, "questions": {"result": q}}


def _parse_answer(kind: str, raw: dict[str, Any], match_value: str = "") -> tuple[object, float, dict[str, float], bool]:
    ans = raw.get("answers", {}).get("result") if isinstance(raw.get("answers"), dict) else {}
    if not isinstance(ans, dict):
        return "", 0.0, {}, False
    raw_probs = ans.get("probabilities")
    probs = {str(k): round(float(v), 4) for k, v in raw_probs.items() if isinstance(v, (int, float))} if isinstance(raw_probs, dict) else {}
    if kind == "yes_no":
        prob = float(ans["probability"] if isinstance(ans.get("probability"), (int, float)) else (ans["noul"] if isinstance(ans.get("noul"), (int, float)) else (1.0 if ans.get("answer") is True else 0.0)))
        val = bool(ans["answer"]) if isinstance(ans.get("answer"), bool) else (prob >= 0.5)
        conf = round(float(ans.get("confidence") or max(prob, 1.0 - prob)), 4)
        return val, conf, probs or {"yes": round(prob, 4), "no": round(1.0 - prob, 4)}, val
    if kind == "choice":
        chosen = str(ans.get("choice") or ans.get("answer") or "")
        conf = round(float(ans.get("confidence") or probs.get(chosen, 0.0)), 4)
        passed = (chosen.strip().lower() == match_value.strip().lower()) if match_value.strip() else bool(chosen)
        return chosen, conf, probs, passed
    val_s = ans.get("score", ans.get("answer", ""))
    conf = round(float(ans.get("confidence") or ans.get("normalized_value") or 0.0), 4)
    passed = (str(val_s).strip().lower() == match_value.strip().lower()) if match_value.strip() else True
    return val_s, conf, probs, passed


def run_decision(
    state: str,
    instructions: str,
    *,
    kind: str = "yes_no",
    options: list[str] | None = None,
    match_value: str = "",
    provider: str = "",
    model: str = "",
    strict_local_only: bool = True,
    root: Path | None = None,
) -> dict[str, object]:
    """Evaluate text with a System One decision model and return typed answer, probabilities & pass bool."""
    cfg = load_decision_config(root)
    prov = (provider or cfg["provider"]).strip().lower()
    if prov not in DECISION_PROVIDERS:
        raise ValueError(f"Unsupported decision provider: {prov}")
    if strict_local_only and prov != "ollama":
        raise ValueError(f"Local-Only Privacy Lock blocks cloud decision provider '{prov}'. Switch to Ollama Local or allow Cloud APIs in Settings.")
    mdl = (model or (cfg["model"] if prov == cfg["provider"] else DEFAULT_MODELS[prov])).strip() or DEFAULT_MODELS[prov]
    key = "" if prov == "ollama" else (get_api_key(prov) or "")
    if prov != "ollama" and not key:
        raise ValueError(f"Missing API key for decision provider '{prov}'. Save it in Settings → AI & Models.")
    safe_kind = kind if kind in {"yes_no", "choice", "score"} else "yes_no"
    url, headers, body = _build_request(prov, mdl, state[:16000], safe_kind, instructions[:1200], options or [], key)
    t0 = time.monotonic()
    with httpx.Client(trust_env=not is_loopback_url(url), follow_redirects=False, timeout=_TIMEOUT) as client:
        res = client.post(url, json=body, headers=headers)
    ms = max(1, int((time.monotonic() - t0) * 1000))
    if res.status_code >= 400:
        raise ValueError(f"Decision model ({prov}/{mdl}) returned HTTP {res.status_code}: {res.text[:160]}")
    payload = res.json() if res.content else {}
    answer, conf, probs, passed = _parse_answer(safe_kind, payload if isinstance(payload, dict) else {}, match_value)
    return {"provider": prov, "model": mdl, "kind": safe_kind, "answer": answer, "confidence": conf, "probabilities": probs, "passed": passed, "latency_ms": ms, "usage": payload.get("usage", {}) if isinstance(payload, dict) else {}}
