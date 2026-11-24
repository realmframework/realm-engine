"""Unit tests for automatic HTTP 429 / 503 retry in tool_calling.call_model_with_tools."""

from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
import pytest

from core.contracts import TutorConfig
from features.tutor_agent import tool_calling


def test_call_model_with_tools_retries_http_429_and_succeeds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("REALM_ENGINE_DATA_DIR", str(tmp_path))
    calls = {"n": 0}
    sleeps: list[float] = []

    class _FakeAsyncClient:
        def __init__(self, **_kw: object) -> None:
            pass

        async def __aenter__(self) -> _FakeAsyncClient:
            return self

        async def __aexit__(self, *_a: object) -> bool:
            return False

        async def post(self, _url: str, **_kw: object) -> httpx.Response:
            calls["n"] += 1
            if calls["n"] == 1:
                return httpx.Response(
                    429,
                    text="request reached organization max RPM: 3, please try again after 1 seconds",
                )
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {"role": "assistant", "content": "Niflheim Records is an independent music label."},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {"prompt_tokens": 120, "completion_tokens": 24},
                },
            )

    async def _fake_sleep(dt: float) -> None:
        sleeps.append(float(dt))

    monkeypatch.setattr(tool_calling.httpx, "AsyncClient", _FakeAsyncClient)
    monkeypatch.setattr(tool_calling.asyncio, "sleep", _fake_sleep)

    cfg = TutorConfig(provider="kimi", model="kimi-k2", api_key="sk-test")
    out = asyncio.run(
        tool_calling.call_model_with_tools(
            [{"role": "user", "content": "Summarize Niflheim Records"}],
            [],
            cfg,
        )
    )
    assert calls["n"] == 2
    assert sum(sleeps) >= 1.2
    assert "Niflheim Records" in str(out["text"])
    assert out["tool_calls"] == []


def test_call_model_with_tools_respects_cancel_during_429_sleep(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("REALM_ENGINE_DATA_DIR", str(tmp_path))

    class _Always429AsyncClient:
        def __init__(self, **_kw: object) -> None:
            pass

        async def __aenter__(self) -> _Always429AsyncClient:
            return self

        async def __aexit__(self, *_a: object) -> bool:
            return False

        async def post(self, _url: str, **_kw: object) -> httpx.Response:
            return httpx.Response(429, headers={"Retry-After": "3"}, text="rate limit")

    checks = {"n": 0}

    def _cancel_mid_sleep() -> None:
        checks["n"] += 1
        if checks["n"] >= 3:
            raise RuntimeError("user cancelled")

    async def _noop_sleep(_dt: float) -> None:
        return None

    monkeypatch.setattr(tool_calling.httpx, "AsyncClient", _Always429AsyncClient)
    monkeypatch.setattr(tool_calling.asyncio, "sleep", _noop_sleep)
    monkeypatch.setattr(tool_calling, "check_cancelled", _cancel_mid_sleep)

    cfg = TutorConfig(provider="kimi", model="kimi-k2", api_key="sk-test")
    with pytest.raises(RuntimeError, match="user cancelled"):
        asyncio.run(tool_calling.call_model_with_tools([{"role": "user", "content": "test"}], [], cfg))
