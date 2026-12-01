"""Exercise saved model discovery and visibility through the desktop API."""

import asyncio
import time
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from core import secrets
from core.contracts import WorkspaceConfig
from core.model_catalog_metadata import DiscoveredCatalog
from features.ui import app as ui_app
from features.ui import model_catalog_refresh as refresh

_API = "/api/model-catalog"
_REFRESH = _API + "/refresh"


@pytest.fixture
def mock_inventory(monkeypatch: pytest.MonkeyPatch) -> Callable[[Callable[[httpx.Request], httpx.Response]], list[httpx.Request]]:
    real_client = httpx.AsyncClient

    def mock(handler: Callable[[httpx.Request], httpx.Response]) -> list[httpx.Request]:
        requests: list[httpx.Request] = []

        def record(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return handler(request)

        monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: real_client(transport=httpx.MockTransport(record), **kw))
        return requests

    return mock


def test_catalog_is_opt_in_durable_and_offline_on_read(area_client, tmp_path, monkeypatch, mock_inventory):
    monkeypatch.setattr(ui_app, "WORKSPACE_CONFIG", WorkspaceConfig(strict_local_only=False))
    assert area_client.post("/api/keys", json={"provider": "openai", "api_key": "synthetic-first-key"}).is_success
    requests = mock_inventory(lambda _: httpx.Response(200, json={"data": [
        {"id": "available-chat"}, {"id": "gpt-image-1"}, {"id": "retired-chat", "shutdown_date": "2020-01-01"},
    ]}))
    assert area_client.get(_API).json()["openai"]["models"] == []
    assert area_client.post(_REFRESH, params={"provider": "openai"}).json()["models"] == [
        {"id": "available-chat", "available": True, "enabled": False},
        {"id": "gpt-image-1", "available": True, "enabled": False, "details": {"kind": "image"}},
    ]
    denied = area_client.patch(_API, params={"provider": "openai", "model": "gpt-image-1"}, json={"enabled": True})
    assert denied.status_code == 422
    assert len(requests) == 1 and requests[0].headers["Authorization"] == "Bearer synthetic-first-key"
    assert requests[0].method == "GET" and requests[0].content == b""
    res = area_client.patch(_API, params={"provider": "openai", "model": "available-chat"}, json={"enabled": True})
    assert res.json()["models"][0]["enabled"]
    reopened = TestClient(ui_app._build_local_app())
    for _ in range(12):
        assert reopened.get(_API, params={"provider": "openai"}).json()["openai"] == res.json()
        assert [row["id"] for row in reopened.get(_API).json()["openai"]["models"]] == ["available-chat"]
    assert len(requests) == 1
    assert "synthetic-first-key" not in (tmp_path / ".model-catalog-openai.json").read_text()
    assert area_client.post("/api/keys", json={"provider": "openai", "api_key": "synthetic-new-key"}).is_success
    assert area_client.get(_API).json()["openai"]["models"] == []


def test_failed_refresh_keeps_catalog_and_success_can_remove_model(area_client, monkeypatch, mock_inventory):
    monkeypatch.setattr(ui_app, "WORKSPACE_CONFIG", WorkspaceConfig(strict_local_only=False, preferred_provider="openai", preferred_model="previous"))
    secrets.save_api_key("openai", "synthetic-key")
    state = [httpx.Response(200, json={"data": [{"id": "previous"}]})]
    requests = mock_inventory(lambda _: state[0])
    params = {"provider": "openai"}
    first = area_client.post(_REFRESH, params=params).json()
    assert first["models"] == [{"id": "previous", "available": True, "enabled": True}]
    for bad in [httpx.Response(302, headers={"Location": "https://other.example/models"}),
                httpx.Response(200, content=b"a" * (1024 * 1024 + 1)),
                httpx.Response(200, json={"data": {"not": "an array"}})]:
        state[0] = bad
        monkeypatch.delitem(refresh._ATTEMPTS, "openai", raising=False)
        assert area_client.post(_REFRESH, params=params).json() == {**first, "status": "failed"}
    assert len(requests) == 4 and {req.url.host for req in requests} == {"api.openai.com"}
    monkeypatch.delitem(refresh._ATTEMPTS, "openai", raising=False)
    state[0] = httpx.Response(200, json={"data": [{"id": "new-chat"}]})
    latest = area_client.post(_REFRESH, params=params).json()
    assert latest["models"] == [
        {"id": "new-chat", "available": True, "enabled": False},
        {"id": "previous", "available": False, "enabled": True},
    ]


def test_lock_and_stale_area_prevent_refresh(area_client, mock_inventory):
    secrets.save_api_key("openai", "synthetic-key")
    requests = mock_inventory(lambda _: httpx.Response(200, json={"data": []}))
    assert area_client.get(_API, params={"provider": "openai"}).status_code == 403
    assert "openai" not in area_client.get(_API).json()
    assert area_client.post(_REFRESH, params={"provider": "openai"}).status_code == 403
    assert area_client.post(_REFRESH, params={"provider": "ollama"}, headers={"x-knowledge-area": "old"}).status_code == 409
    assert not requests


@pytest.mark.asyncio
async def test_daily_refresh_coalesces_and_discards_stale_result(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    active = WorkspaceConfig(strict_local_only=False)
    starts, release = asyncio.Event(), asyncio.Event()
    secrets.save_api_key("openai", "synthetic-key")
    target = lambda _p, _key, _base: ("https://api.openai.com/v1/models", {})  # noqa: E731

    async def fetch(*_args: object) -> DiscoveredCatalog:
        starts.set()
        await release.wait()
        return {"models": ["current-chat"]}

    def config() -> WorkspaceConfig:
        return active

    first = asyncio.create_task(refresh.refresh(tmp_path, config, "openai", target, fetch))
    await starts.wait()
    assert await refresh.refresh(tmp_path, config, "openai", target, fetch, manual=True) == "busy"
    active = WorkspaceConfig(strict_local_only=True)
    release.set()
    assert await first == "changed"
    assert not (tmp_path / ".model-catalog-openai.json").exists()
    active = WorkspaceConfig(strict_local_only=False)
    monkeypatch.delitem(refresh._ATTEMPTS, "openai")
    assert await refresh.refresh(tmp_path, config, "openai", target, fetch) == "updated"
    assert await refresh.refresh(tmp_path, config, "openai", target, fetch) == "recent"
    now = time.time()
    monkeypatch.setattr(refresh.time, "time", lambda: now + 86401)
    monkeypatch.delitem(refresh._ATTEMPTS, "openai")
    assert await refresh.refresh(tmp_path, config, "openai", target, fetch) == "updated"


def test_catalog_sorts_persisted_metadata_and_normalizes_xai_prices(area_client, monkeypatch, mock_inventory):
    monkeypatch.setattr(ui_app, "WORKSPACE_CONFIG", WorkspaceConfig(strict_local_only=False))
    secrets.save_api_key("xai", "synthetic-key")
    requests = mock_inventory(lambda _: httpx.Response(200, json={"data": [
        {"id": "unknown-date", "prompt_text_token_price": "estimated"},
        {"id": "older-model-2025-09-01"},
        {"id": "newer-model", "created_at": "2026-04-12T08:30:00Z", "display_name": "Newer model",
         "input_modalities": ["text", "image"], "output_modalities": ["text"],
         "prompt_text_token_price": 12500, "completion_text_token_price": 25000},
    ]}))
    params = {"provider": "xai"}
    assert area_client.post(_REFRESH, params=params).is_success
    rows = area_client.get(_API, params=params).json()["xai"]["models"]
    assert [row["id"] for row in rows] == ["newer-model", "older-model-2025-09-01", "unknown-date"]
    assert rows[0]["details"] == {"date": "2026-04-12", "name": "Newer model", "kind": "vision", "rates": [1.25, 2.5]}
    assert rows[1]["details"] == {"date": "2025-09-01"} and rows[2].get("details") is None
    assert len(requests) == 1
