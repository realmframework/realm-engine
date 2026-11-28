"""Exercise update consent and release metadata checks at the desktop HTTP entry point."""

from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from core.contracts import WorkspaceConfig
from features.ui import app as ui_app
from features.ui import update_routes as updates

_CHECK = "/api/updates/check"
_DOWNLOAD = f"{updates.RELEASES_URL}/download/v1.2.0/REALM-Engine-1.2.0-macos-apple-silicon.dmg"


@pytest.fixture
def release(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    monkeypatch.setattr(updates, "APP_VERSION", "1.1.9")
    monkeypatch.setattr(updates, "_installer_platform", lambda: ("macos-apple-silicon.dmg", "macOS", "14.2"))
    monkeypatch.setattr(ui_app, "WORKSPACE_CONFIG", WorkspaceConfig(strict_local_only=False))
    return {
        "tag_name": "v1.2.0", "draft": False, "prerelease": False, "published_at": "2026-11-28T10:00:00Z", "immutable": True,
        "assets": [{"browser_download_url": _DOWNLOAD, "name": _DOWNLOAD.rsplit("/", 1)[1], "size": 200,
                    "state": "uploaded", "label": "macOS 13.0.0+", "digest": "sha256:" + "a" * 64}],
    }


def test_manual_check_uses_fixed_public_feed_and_blocks_network_when_locked(
    area_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, release: dict[str, Any],
) -> None:
    calls: list[str] = []

    def serve(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        assert request.method == "GET" and str(request.url) == updates.LATEST_URL
        assert not {"authorization", "cookie", "x-api-key"}.intersection(request.headers.keys())
        assert request.headers["accept-encoding"] == "identity" and request.content == b""
        return httpx.Response(200, json=release)

    original = httpx.AsyncClient
    monkeypatch.setattr(updates.httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(serve), **kwargs))
    assert area_client.get(_CHECK).status_code == 405
    assert area_client.post(_CHECK, headers={"Origin": "https://outside.example"}).status_code == 403
    assert not calls
    assert area_client.post(_CHECK, headers={"X-Api-Key": "synthetic"}).json() == {
        "status": "available", "installed": "1.1.9", "latest": "1.2.0",
        "notes_url": f"{updates.RELEASES_URL}/tag/v1.2.0", "download_url": _DOWNLOAD, "size": 200,
    }
    monkeypatch.setattr(ui_app, "WORKSPACE_CONFIG", WorkspaceConfig(strict_local_only=True))
    assert area_client.post(_CHECK).json()["status"] == "locked"
    monkeypatch.setattr(ui_app, "WORKSPACE_CONFIG", WorkspaceConfig(strict_local_only=False))
    policy = tmp_path / "policy.json"
    policy.write_text('{"enforce_local_only": true}', encoding="utf-8")
    monkeypatch.setenv("REALM_POLICY_PATH", str(policy))
    assert area_client.post(_CHECK).json()["status"] == "locked"
    assert calls == [updates.LATEST_URL]


@pytest.mark.parametrize(("key", "value"), [
    ("browser_download_url", "https://elsewhere.example/installer"), ("label", "macOS 15.0.0+"), ("digest", None),
    ("name", "wrong-architecture.dmg"), ("size", 0),
])
def test_installers_require_matching_reviewed_metadata(
    area_client: TestClient, monkeypatch: pytest.MonkeyPatch, release: dict[str, Any], key: str, value: object,
) -> None:
    release["assets"][0][key] = value

    async def fetch() -> object:
        return release

    monkeypatch.setattr(updates, "_fetch_public_release", fetch)
    result = area_client.post(_CHECK).json()
    assert result["status"] == "release_only" and "download_url" not in result


@pytest.mark.parametrize(("change", "status"), [
    ({"immutable": False}, "release_only"), ({"tag_name": "v1.1.8"}, "current"),
    ({"prerelease": True}, "unavailable"), ({"draft": True}, "unavailable"),
])
def test_stable_release_selection(
    area_client: TestClient, monkeypatch: pytest.MonkeyPatch, release: dict[str, Any], change: dict[str, Any], status: str,
) -> None:
    async def fetch() -> object:
        return release | change

    monkeypatch.setattr(updates, "_fetch_public_release", fetch)
    result = area_client.post(_CHECK).json()
    assert result["status"] == status and "download_url" not in result


@pytest.mark.parametrize("redirect", [True, False])
def test_feed_rejects_redirects_and_oversized_responses(
    area_client: TestClient, monkeypatch: pytest.MonkeyPatch, release: dict[str, Any], redirect: bool,
) -> None:
    calls: list[str] = []

    def serve(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        if redirect:
            return httpx.Response(302, headers={"Location": "https://elsewhere.example/metadata"})
        return httpx.Response(200, content=b" " * (updates._MAX_METADATA + 1))

    original = httpx.AsyncClient
    monkeypatch.setattr(updates.httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(serve), **kwargs))
    assert area_client.post(_CHECK).json()["status"] == "unavailable"
    assert calls == [updates.LATEST_URL]
