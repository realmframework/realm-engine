"""Unit tests for System One Decision Models (TypeSafe Jev, OpenAI Luna, Gemini, Ollama) & Built-in model metadata."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from core import decision_models, local_ai_catalog, secrets


def test_builtin_local_ai_catalog_exposes_real_model_names_and_repos() -> None:
    names = {local_ai_catalog.preset_meta(p)[0] for p in local_ai_catalog.MODEL_PRESETS}
    assert "Qwen3.5 2B" in names and "Qwen3.5 9B" in names and "Muse Glimmer 30B" in names
    for preset in local_ai_catalog.MODEL_PRESETS:
        m_name, m_repo, m_quant = local_ai_catalog.preset_meta(preset)
        assert m_name and m_repo and m_quant


def test_decision_models_config_and_all_four_providers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_ENGINE_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(secrets, "SECRETS_FILE", tmp_path / "secrets.json")
    secrets.save_api_key("typesafe", "ts-test-secret-123456")
    secrets.save_api_key("openai", "sk-openai-secret-123456")
    secrets.save_api_key("gemini", "AIza-gemini-secret-123456")
    assert secrets.key_status_map()["typesafe"]["configured"] is True

    saved = decision_models.save_decision_config("typesafe", "jev-latest", root=tmp_path)
    assert saved == {"provider": "typesafe", "model": "jev-latest"}
    assert decision_models.load_decision_config(tmp_path) == saved

    # Strict Local-Only Lock blocks cloud decision providers
    with pytest.raises(ValueError, match="Local-Only Privacy Lock"):
        decision_models.run_decision("hello", "Is urgent?", provider="typesafe", strict_local_only=True, root=tmp_path)

    captured: list[tuple[str, httpx.Headers, dict[str, object]]] = []

    def handle(req: httpx.Request) -> httpx.Response:
        captured.append((str(req.url), req.headers, json.loads(req.content)))
        if req.url.host == "api.openai.com":
            return httpx.Response(200, json={"answers": {"result": {"type": "predicate", "probability": 0.91}}})
        if req.url.host == "generativelanguage.googleapis.com":
            return httpx.Response(200, json={"answers": {"result": {"type": "noul", "noul": 0.88, "confidence": 0.88}}})
        return httpx.Response(200, json={"answers": {"result": {"type": "choice", "choice": "technical", "probabilities": {"billing": 0.05, "technical": 0.95}, "confidence": 0.95}}})

    client_cls = httpx.Client
    monkeypatch.setattr(decision_models.httpx, "Client", lambda **kw: client_cls(transport=httpx.MockTransport(handle), **kw))
    reservations: list[str] = []

    r_ts = decision_models.run_decision("500 error", "Team?", kind="choice", options=["billing", "technical"], match_value="technical", provider="typesafe", strict_local_only=False, root=tmp_path, admit_cloud=lambda provider, *_: reservations.append(provider))
    assert r_ts["answer"] == "technical" and r_ts["passed"] is True
    assert captured[-1][0] == "https://api.typesafe.ai/v1/systemone"
    assert captured[-1][1]["Authorization"] == "Bearer ts-test-secret-123456"

    r_oai = decision_models.run_decision("refund please", "Refund?", kind="yes_no", provider="openai", strict_local_only=False, root=tmp_path, admit_cloud=lambda provider, *_: reservations.append(provider))
    assert r_oai["answer"] is True and r_oai["passed"] is True
    assert captured[-1][0] == "https://api.openai.com/v1/decisions"
    assert captured[-1][2]["model"] == "gpt-6-luna"

    r_gem = decision_models.run_decision("deadline Friday", "Has deadline?", kind="yes_no", provider="gemini", strict_local_only=False, root=tmp_path, admit_cloud=lambda provider, *_: reservations.append(provider))
    assert r_gem["answer"] is True and r_gem["passed"] is True
    assert captured[-1][0] == "https://generativelanguage.googleapis.com/v1beta/decisions"
    assert "x-goog-api-key" in captured[-1][1]

    # Ollama local decision model works even under strict_local_only=True
    r_ol = decision_models.run_decision("500 error", "Team?", kind="choice", options=["billing", "technical"], match_value="billing", provider="ollama", model="nimble", strict_local_only=True, root=tmp_path)
    assert r_ol["answer"] == "technical" and r_ol["passed"] is False
    assert captured[-1][0].endswith("/v1/systemone")
