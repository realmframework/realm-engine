"""Adversarial & regression tests for F-01 (nonlocal Host spoofing) & F-02 (Companion route allowlist)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from starlette.types import Scope

import desktop_app
import main as main_cli
from core import companion, http_guard
from features.ui import app as ui_app


def _make_scope(
    method: str, path: str, host: str, peer: str | None, *,
    scheme: str = "http", query: bytes = b"", headers: list[tuple[bytes, bytes]] | None = None,
    companion_listener: bool = False,
) -> tuple[Scope, dict[bytes, bytes], bool]:
    hdrs: list[tuple[bytes, bytes]] = [(b"host", host.encode("latin-1")), *(headers or [])]
    sc: Scope = {"type": "http", "scheme": scheme, "method": method, "path": path, "query_string": query, "headers": hdrs}
    if peer is not None:
        sc["client"] = (peer, 54321)
    if companion_listener:
        sc["realm_companion_listener"] = True
    hmap, has_dup = http_guard.collect_headers(sc)
    return sc, hmap, has_dup


def test_f01_nonloopback_host_spoofing_missing_peer_and_forwarded_headers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    (tmp_path / "workspace.json").write_text(json.dumps({"mobile_companion_enabled": True}), encoding="utf-8")

    for peer in ("192.168.1.44", "10.0.0.9", "100.64.0.22", "203.0.113.9"):
        for host in ("127.0.0.1:8000", "localhost:8000", "[::1]:8000", "testserver"):
            for method, path in (("GET", "/api/workspace"), ("POST", "/api/terminal/sessions"), ("GET", "/api/browser/vault/lgn_1/reveal"), ("POST", "/api/programming/api-lab/send")):
                sc, hm, dup = _make_scope(method, path, host, peer)
                res = http_guard.validate_local_request(sc, hm, dup)
                assert res is not None and res[0] == 403

    for bad_peer in (None, "", "not-an-ip"):
        sc, hm, dup = _make_scope("GET", "/api/workspace", "127.0.0.1:8000", bad_peer)
        res = http_guard.validate_local_request(sc, hm, dup)
        assert res is not None and res[0] == 403

    for hdr in (b"x-forwarded-for", b"x-forwarded-host", b"x-forwarded-proto", b"forwarded"):
        sc, hm, dup = _make_scope("GET", "/api/workspace", "127.0.0.1:8000", "127.0.0.1", headers=[(hdr, b"1.2.3.4")])
        res = http_guard.validate_local_request(sc, hm, dup)
        assert res is not None and res[0] == 403

    for hdr in (b"host", b"origin", b"x-forwarded-for", b"forwarded"):
        sc, hm, dup = _make_scope("GET", "/api/workspace", "127.0.0.1:8000", "127.0.0.1", headers=[(hdr, b"a"), (hdr, b"b")])
        res = http_guard.validate_local_request(sc, hm, dup)
        assert res is not None and res[0] == 400

    sc_ok, hm_ok, dup_ok = _make_scope("GET", "/api/workspace", "127.0.0.1:8000", "127.0.0.1")
    assert http_guard.validate_local_request(sc_ok, hm_ok, dup_ok) is None


def test_f01_cli_and_desktop_refuse_insecure_nonloopback_admin_bind(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_ALLOW_NON_LOOPBACK", raising=False)
    monkeypatch.delenv("REALM_MODE", raising=False)
    with pytest.raises(SystemExit) as exc:
        main_cli.main(["--host", "0.0.0.0", "--port", "8000"])
    assert exc.value.code == 2

    (tmp_path / "workspace.json").write_text(json.dumps({"mobile_companion_enabled": True}), encoding="utf-8")
    seen_hosts: list[str] = []

    class _FakeServer:
        def __init__(self, cfg: object) -> None:
            seen_hosts.append(str(getattr(cfg, "host", "")))
            self.should_exit = False
        def run(self, **_kwargs: object) -> None:
            return None

    monkeypatch.setattr(desktop_app, "load_asgi_app", lambda: object())
    monkeypatch.setattr(desktop_app, "find_available_port", lambda p, h="127.0.0.1": p)
    monkeypatch.setattr(desktop_app.uvicorn, "Server", _FakeServer)
    monkeypatch.setattr(desktop_app, "wait_for_owned_server", lambda *_a, **_kw: None)
    monkeypatch.setattr(desktop_app, "smoke_check", lambda *_a, **_kw: None)
    monkeypatch.setattr(desktop_app.companion, "start_companion_tls_listener", lambda *_a, **_kw: None)
    desktop_app.run_native_desktop(port=8123, smoke_only=False, window_runner=lambda *_a: None)
    assert seen_hosts == ["127.0.0.1"]


def test_f02_companion_default_deny_route_enumeration_and_search_restrictions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    (tmp_path / "workspace.json").write_text(json.dumps({"mobile_companion_enabled": True}), encoding="utf-8")
    cookie_val = companion.sign_session_cookie(tmp_path)
    cookie_hdr = [(b"cookie", f"{companion.COOKIE_NAME}={cookie_val}".encode())]
    post_hdr = [*cookie_hdr, (b"origin", b"https://100.64.0.9:8443"), (b"content-type", b"application/json")]

    for method, path, hdrs in (("GET", "/api/memory", cookie_hdr), ("POST", "/api/channels/capture", post_hdr), ("GET", "/api/search", cookie_hdr), ("GET", "/api/social", cookie_hdr)):
        sc, hm, dup = _make_scope(method, path, "100.64.0.9:8443", "100.64.0.22", scheme="https", headers=hdrs)
        assert http_guard.validate_local_request(sc, hm, dup) is None

    for qs in (b"q=hi&ask_tutor=true", b"q=hi&use_web_search=1", b"q=hi&provider=openai"):
        sc, hm, dup = _make_scope("GET", "/api/search", "100.64.0.9:8443", "100.64.0.22", scheme="https", query=qs, headers=cookie_hdr)
        res = http_guard.validate_local_request(sc, hm, dup)
        assert res is not None and res[0] == 403

    tok = companion.load_or_create_secrets(tmp_path)["pairing_token"]
    sc_b, hm_b, dup_b = _make_scope("GET", "/api/memory", "100.64.0.9:8443", "100.64.0.22", scheme="https", headers=[(b"authorization", f"Bearer {tok}".encode())])
    res_b = http_guard.validate_local_request(sc_b, hm_b, dup_b)
    assert res_b is not None and res_b[0] == 401

    local_app = ui_app._build_local_app()
    allowed_pairs = {
        ("GET", "/companion"), ("GET", "/companion/manifest.webmanifest"),
        ("GET", "/favicon.ico"), ("GET", "/healthz"),
        ("POST", "/api/companion/pair"), ("POST", "/api/companion/logout"),
        *companion.COMPANION_API_ROUTES,
    }
    checked_denied, seen_sensitive = 0, set()
    for raw_path, ops in local_app.openapi().get("paths", {}).items():
        concrete = re.sub(r"\{[^}]+\}", "test_id", str(raw_path))
        for raw_method in ops:
            method = str(raw_method).upper()
            if method not in {"GET", "POST", "PUT", "DELETE", "PATCH"} or (method, concrete) in allowed_pairs:
                continue
            hdrs = post_hdr if method in {"POST", "PUT", "DELETE", "PATCH"} else cookie_hdr
            sc, hm, dup = _make_scope(method, concrete, "100.64.0.9:8443", "100.64.0.22", scheme="https", headers=hdrs)
            res = http_guard.validate_local_request(sc, hm, dup)
            assert res is not None and res[0] == 403, f"Companion leaked route: {method} {concrete}"
            checked_denied += 1
            seen_sensitive.add(concrete)
    assert checked_denied >= 100
    for critical in ("/api/terminal/sessions", "/api/browser/vault/test_id/reveal", "/api/programming/api-lab/send", "/api/backup/export", "/api/workspace", "/api/companion/status"):
        assert critical in seen_sensitive

    sc_l, hm_l, dup_l = _make_scope("GET", "/api/workspace", "127.0.0.1:8443", "127.0.0.1", scheme="https", headers=cookie_hdr, companion_listener=True)
    res_l = http_guard.validate_local_request(sc_l, hm_l, dup_l)
    assert res_l is not None and res_l[0] == 403
