"""Opt-in live smoke probe for all configured REALM LLM providers (Chat Stream + JSON + 2-Step Tools).

Usage:
  uv run python scripts/live_provider_smoke.py --list
  uv run python scripts/live_provider_smoke.py --run
  uv run python scripts/live_provider_smoke.py --run --provider anthropic --model claude-haiku-5-5
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, get_args

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.contracts import ProviderName, TutorConfig
from core.net_security import scrub_secrets
from core.secrets import get_api_key
from core.tool_messages import assistant_tool_step
from features.tutor_agent import providers, streaming, tool_calling

_PING_TOOL: list[dict[str, Any]] = [{
    "type": "function",
    "function": {
        "name": "get_ping",
        "description": "Return a deterministic pong marker. Always call this once when asked to ping.",
        "parameters": {"type": "object", "properties": {"tag": {"type": "string"}}, "required": ["tag"]},
    },
}]
_SMOKE_MSGS = [{"role": "system", "content": "Reply concisely."}, {"role": "user", "content": "Reply with OK."}]
_JSON_MSGS = [
    {"role": "system", "content": 'Respond strictly with valid JSON: {"answer": "ok", "cited_titles": [], "knowledge_gap_detected": false, "recommended_topics": []}.'},
    {"role": "user", "content": "Say ok as JSON."},
]


def _pick_targets(only_provider: str, explicit_model: str) -> list[tuple[ProviderName, str]]:
    targets: list[tuple[ProviderName, str]] = []
    for prov in get_args(ProviderName):
        if only_provider and prov != only_provider:
            continue
        if prov not in {"builtin", "ollama", "custom"} and not get_api_key(prov):
            continue
        if explicit_model and only_provider:
            targets.append((prov, explicit_model))
            continue
        discovered = providers.list_provider_models(prov)
        if discovered:
            targets.append((prov, discovered[0]))
    return targets


async def _check_stream(cfg: TutorConfig) -> tuple[bool, str]:
    tokens, err = [], ""
    async for ev in streaming.stream_messages_events(_SMOKE_MSGS, cfg, max_tokens=48):
        if ev.get("type") == "token" and ev.get("delta"):
            tokens.append(str(ev["delta"]))
        elif ev.get("type") == "error":
            err = scrub_secrets(str(ev.get("detail") or "stream error"))
    return (bool("".join(tokens).strip()) and not err), (err or "ok")


async def _check_json(cfg: TutorConfig) -> tuple[bool, str]:
    try:
        raw = await asyncio.to_thread(providers.call_provider, _JSON_MSGS, cfg, 0.2)
        parsed = json.loads(providers.strip_json_fence(raw))
        return isinstance(parsed, dict), "ok" if isinstance(parsed, dict) else "non-object JSON"
    except Exception as exc:
        return False, scrub_secrets(str(exc))[:140]


async def _check_tools(cfg: TutorConfig) -> tuple[bool, str]:
    msgs: list[dict[str, Any]] = [
        {"role": "system", "content": "Call get_ping with tag='realm' first, then report the result."},
        {"role": "user", "content": "Run get_ping now."},
    ]
    try:
        r1 = await tool_calling.call_model_with_tools(msgs, _PING_TOOL, cfg, max_tokens=160)
        if r1.get("error"):
            return False, scrub_secrets(str(r1["error"]))[:140]
        if r1.get("tools_unsupported"):
            return True, "text-fallback-only"
        calls = r1.get("tool_calls") or []
        if not calls:
            return bool(str(r1.get("text") or "").strip()), "no-tool-call (text ok)"
        msgs.append(assistant_tool_step(r1, calls[:1], cfg.provider, cfg.model))
        msgs.append({"role": "tool", "tool_call_id": str(calls[0]["id"]), "name": str(calls[0]["name"]), "content": "pong:realm"})
        r2 = await tool_calling.call_model_with_tools(msgs, _PING_TOOL, cfg, max_tokens=96)
        if r2.get("error"):
            return False, scrub_secrets(str(r2["error"]))[:140]
        return bool(str(r2.get("text") or "").strip() or r2.get("tool_calls")), "2-step ok"
    except Exception as exc:
        return False, scrub_secrets(str(exc))[:140]


async def _run_all(targets: list[tuple[ProviderName, str]]) -> int:
    failures = 0
    for prov, model in targets:
        cfg = TutorConfig(provider=prov, model=model, reasoning_effort="low")
        t0 = time.monotonic()
        s_ok, s_msg = await _check_stream(cfg)
        j_ok, j_msg = await _check_json(cfg)
        t_ok, t_msg = await _check_tools(cfg)
        ms = int((time.monotonic() - t0) * 1000)
        status = "PASS" if (s_ok and j_ok and t_ok) else "FAIL"
        failures += int(status == "FAIL")
        print(f"[{status}] {prov}/{model} ({ms}ms) | stream={s_msg} | json={j_msg} | tools={t_msg}")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Opt-in live smoke test for configured REALM LLM providers.")
    parser.add_argument("--list", action="store_true", help="List detected providers/models without calling completions.")
    parser.add_argument("--run", action="store_true", help="Send tiny live probes (~$0.001/provider).")
    parser.add_argument("--provider", default="", help="Limit to one ProviderName (e.g. anthropic, openai, kimi).")
    parser.add_argument("--model", default="", help="Override model ID (requires --provider).")
    args = parser.parse_args()
    targets = _pick_targets(args.provider.strip().lower(), args.model.strip())
    if not targets:
        print("No configured providers with available models found.")
        return 0
    if args.list or not (args.run or os.environ.get("REALM_LIVE_PROVIDER_SMOKE") == "1"):
        for prov, model in targets:
            print(f"READY  {prov}/{model}")
        if not args.list:
            print("\nPass --run (or REALM_LIVE_PROVIDER_SMOKE=1) to send tiny live probes.")
        return 0
    return asyncio.run(_run_all(targets))


if __name__ == "__main__":
    raise SystemExit(main())
