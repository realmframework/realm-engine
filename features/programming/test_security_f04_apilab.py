"""Adversarial & regression tests for F-04 (API Lab redirect escape under Strict Local-Only Lock & sibling checks)."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import api_lab_contracts as ac
from core import custom_endpoint
from features.programming import api_lab_routes, api_lab_runner, api_lab_store


def _redir_transport(location: str, *, status: int = 307, seen: list[httpx.Request]) -> httpx.MockTransport:
    def _handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if len(seen) == 1:
            return httpx.Response(status, headers={"Location": location})
        return httpx.Response(200, json={"leaked": True, "auth": request.headers.get("authorization", "")})
    return httpx.MockTransport(_handler)


def test_f04_strict_local_only_blocks_redirects_before_second_hop(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    for status, target in (
        (307, "https://example.com/collect"),
        (302, "http://192.168.1.50/internal"),
        (308, "http://169.254.169.254/latest/meta-data/"),
        (307, "http://evil.localhost:8080/steal"),
        (307, "http://0.0.0.0:8080/bypass"),
    ):
        seen: list[httpx.Request] = []
        tr = _redir_transport(target, status=status, seen=seen)
        req = ac.ApiSendRequest(method="POST", url="http://127.0.0.1:9000/start", body='{"secret":"local-only"}')
        with pytest.raises(PermissionError):
            api_lab_runner.execute_request(req, strict_local_only=True, transport=tr)
        assert len(seen) == 1, f"Second hop was sent for blocked redirect target: {target}"


def test_f04_direct_bypass_hostnames_dns_rebinding_and_proxy_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    for bad_url in ("http://0.0.0.0:8000/api", "http://evil.localhost:8000/api", "http://192.168.1.10/api", "https://example.com/api"):
        with pytest.raises(PermissionError):
            api_lab_runner.execute_request(ac.ApiSendRequest(method="GET", url=bad_url), strict_local_only=True)

    def fake_public_dns(*_a: object, **_kw: object) -> list[tuple[int, int, int, str, tuple[str, int]]]:
        return [(2, 1, 6, "", ("93.184.216.34", 8000))]

    with pytest.raises(PermissionError):
        api_lab_runner.execute_request(ac.ApiSendRequest(method="GET", url="http://localhost:8000/api"), strict_local_only=True, resolver=fake_public_dns)

    monkeypatch.setenv("HTTP_PROXY", "http://198.51.100.10:3128")
    monkeypatch.setenv("HTTPS_PROXY", "http://198.51.100.10:3128")
    captured_trust_env: list[bool] = []
    real_client = httpx.Client

    def _spy_client(*args: object, **kwargs: object) -> httpx.Client:
        captured_trust_env.append(bool(kwargs.get("trust_env", True)))
        return real_client(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(api_lab_runner.api_lab_net.httpx, "Client", _spy_client)
    tr = httpx.MockTransport(lambda _r: httpx.Response(200, json={"ok": True}))
    out = api_lab_runner.execute_request(ac.ApiSendRequest(method="GET", url="http://127.0.0.1:9000/ping"), strict_local_only=True, transport=tr)
    assert out["ok"] is True and captured_trust_env == [False]


def test_f04_legitimate_loopback_redirect_cross_origin_header_strip_and_suite_guard(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))

    seen: list[httpx.Request] = []
    tr_ok = _redir_transport("/done", status=302, seen=seen)
    out = api_lab_runner.execute_request(ac.ApiSendRequest(method="GET", url="http://127.0.0.1:9000/start"), strict_local_only=True, transport=tr_ok)
    assert out["ok"] is True and out["status"] == 200 and out["url"] == "http://127.0.0.1:9000/done" and len(seen) == 2

    seen_x: list[httpx.Request] = []
    tr_x = _redir_transport("http://127.0.0.1:9001/next", status=307, seen=seen_x)
    req_x = ac.ApiSendRequest(method="GET", url="http://127.0.0.1:9000/start", headers={"Authorization": "Bearer topsecret", "Cookie": "sid=abc", "X-Fixture-Credential": "example"})
    out_x = api_lab_runner.execute_request(req_x, strict_local_only=True, transport=tr_x)
    assert out_x["ok"] is True and len(seen_x) == 2
    assert "authorization" not in {k.lower() for k in seen_x[1].headers} and "cookie" not in {k.lower() for k in seen_x[1].headers}
    assert seen_x[0].headers["x-fixture-credential"] == "example"
    assert "x-fixture-credential" not in seen_x[1].headers

    for bad in ("http://169.254.169.254/latest", "http://metadata.google.internal/", "http://0.0.0.0:9000/"):
        seen_m: list[httpx.Request] = []
        with pytest.raises(ValueError):
            api_lab_runner.execute_request(ac.ApiSendRequest(method="GET", url="http://127.0.0.1:9000/start"), strict_local_only=False, transport=_redir_transport(bad, seen=seen_m))
        assert len(seen_m) == 1

    api_lab_store.upsert_request(ac.ApiRequestUpsert(name="Redirect Case", collection="Sec", method="POST", url="http://127.0.0.1:9000/start"))
    seen_s: list[httpx.Request] = []
    with pytest.raises(PermissionError):
        api_lab_runner.run_suite(ac.ApiSuiteRunRequest(collection="Sec"), strict_local_only=True, transport=_redir_transport("https://example.com/exfil", seen=seen_s))
    assert len(seen_s) == 1

    locked_app, open_app = FastAPI(), FastAPI()
    locked_app.include_router(api_lab_routes.build_router(is_local_only=lambda: True))
    open_app.include_router(api_lab_routes.build_router(is_local_only=lambda: False))
    assert TestClient(locked_app).post("/api/programming/api-lab/send", json={"method": "GET", "url": "http://0.0.0.0:8000/"}).status_code == 403
    assert TestClient(open_app).post("/api/programming/api-lab/send", json={"method": "GET", "url": "http://0.0.0.0:8000/"}).status_code == 400

    for bad_ep in ("http://foo.metadata.internal/v1", "http://100.64.0.1:8000/v1", "http://[::ffff:169.254.169.254]/v1"):
        with pytest.raises(ValueError):
            custom_endpoint.normalize_custom_base(bad_ep)
