"""Unit tests for the native desktop app launcher without opening a real GUI window."""

import socket
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from urllib.parse import urlsplit
from urllib.request import url2pathname

import pytest
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient

import desktop_app
from core import desktop_access
from core.desktop_access import protect_desktop


def test_find_available_port_falls_back_when_preferred_is_busy() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
        occupied.bind(("127.0.0.1", 0))
        occupied.listen(1)
        busy_port = int(occupied.getsockname()[1])
        chosen = desktop_app.find_available_port(preferred=busy_port)
        assert chosen != busy_port and 1 <= chosen <= 65535


def test_admin_listener_requires_owner_session(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen_companion: list[bool] = []

    async def admin(request: Request) -> JSONResponse:
        seen_companion.append(bool(request.scope.get("realm_companion_listener")))
        return JSONResponse({"allowed": True})

    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_COMPANION_PUBLIC_URL", raising=False)
    inner = Starlette(routes=[Route("/api/admin", admin), Route("/api/workspace/logo", admin)])
    app, bootstrap, _ = protect_desktop(inner, 8123)
    client = TestClient(app, base_url="http://127.0.0.1:8123")
    entry, key = bootstrap.split("#", 1)
    assert client.get("/api/admin").status_code == 401
    assert client.post(entry, content="invalid").status_code == 403
    assert client.post(entry, content=key, headers={"origin": "http://127.0.0.1:8124"}).status_code == 403
    boot = client.post(entry, content=key)
    tok = boot.headers.get("X-Realm-Desktop-Token", "")
    assert boot.status_code == 204 and len(tok) >= 24
    # Cookie alone without origin-bound sessionStorage token must NOT authorize /api/* calls
    assert client.get("/api/admin").status_code == 401
    assert client.get("/api/admin", headers={"X-Realm-Desktop-Token": "wrong"}).status_code == 401
    assert client.get("/api/admin", headers={"X-Realm-Desktop-Token": tok}).json() == {"allowed": True}
    # Browser-native GETs (e.g. logo/media/downloads) still work with HttpOnly cookie
    assert client.get("/api/workspace/logo").status_code == 200
    assert client.get("/api/admin", headers={"Host": "localhost:8123", "X-Realm-Desktop-Token": tok}).status_code == 401
    restarted, _, _ = protect_desktop(inner, 8123)
    other = TestClient(restarted, base_url="http://127.0.0.1:8123", cookies=client.cookies)
    assert other.get("/api/admin", headers={"X-Realm-Desktop-Token": tok}).status_code == 401


def test_run_native_desktop_opens_window_and_stops_server_cleanly(monkeypatch: pytest.MonkeyPatch) -> None:
    events: list[str] = []
    server = SimpleNamespace(run=lambda: events.append("run"), should_exit=False)
    monkeypatch.setattr(desktop_app, "load_asgi_app", lambda: object())
    monkeypatch.setattr(desktop_app.uvicorn, "Server", lambda _cfg: server)
    monkeypatch.setattr(desktop_app, "wait_for_owned_server", lambda *_args: events.append("owned"))

    def fake_thread(**_kw: object) -> SimpleNamespace:
        return SimpleNamespace(
            start=lambda: events.append("start"),
            is_alive=lambda: True,
            join=lambda timeout=None: events.append(f"join:{timeout}"),
        )

    monkeypatch.setattr(desktop_app.threading, "Thread", fake_thread)

    def fake_window(url: str, title: str) -> None:
        events.append(f"window:{title}@{url.split('#', 1)[0]}")

    port = desktop_app.run_native_desktop(port=0, title="REALM Engine", window_runner=fake_window)
    assert 1 <= port <= 65535
    assert server.should_exit is True
    assert events == ["start", "owned", f"window:REALM Engine@http://127.0.0.1:{port}/_realm_desktop_access", "join:5"]


def test_main_ignores_macos_psn_arg_and_seeds_starter_vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[dict[str, Any]] = []
    monkeypatch.setattr(desktop_app, "run_native_desktop", lambda **kw: seen.append(kw) or 8000)
    desktop_app.main(["-psn_0_123456", "--data-dir", str(tmp_path), "--smoke-test"])
    assert (tmp_path / "knowledge_base" / "welcome.md").is_file()
    assert seen == [{"port": 8000, "title": "REALM Engine", "smoke_only": True}]


def test_main_rejects_invalid_port() -> None:
    with pytest.raises(SystemExit):
        desktop_app.main(["--port", "0"])


def test_committed_macos_quit_deletes_the_private_browser_handoff(monkeypatch: pytest.MonkeyPatch) -> None:
    callbacks: list[Any] = []
    removed: list[object] = []
    quit_confirmed: list[bool] = []
    observer = object()

    def subscribe(name: str, _sender: object, _queue: object, callback: Any) -> object:
        assert name == "WillTerminate"
        callbacks.append(callback)
        return observer

    center = SimpleNamespace(addObserverForName_object_queue_usingBlock_=subscribe, removeObserver_=removed.append)
    modules = {
        "AppKit": SimpleNamespace(NSApplicationWillTerminateNotification="WillTerminate"),
        "Foundation": SimpleNamespace(NSNotificationCenter=SimpleNamespace(defaultCenter=lambda: center)),
    }
    monkeypatch.setattr(desktop_access.sys, "platform", "darwin")
    monkeypatch.setattr(desktop_access.importlib, "import_module", modules.__getitem__)
    url = "http://127.0.0.1:8123/_realm_desktop_access#test-launch-token"
    external, handoff = desktop_access.prepare_browser_handoff(url)
    assert handoff is not None
    path = Path(url2pathname(urlsplit(external).path))
    stop = desktop_access.observe_macos_quit(handoff.cleanup, lambda: quit_confirmed.append(True))
    assert stop is not None and path.is_file() and not quit_confirmed
    callbacks[0](object())
    assert not path.exists() and quit_confirmed == [True]
    stop()
    assert removed == [observer]
