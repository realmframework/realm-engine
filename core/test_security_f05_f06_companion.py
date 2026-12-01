"""Adversarial & regression tests for F-05 (Companion HTTPS transport) & F-06 (server-enforced session expiry)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from starlette.types import Scope

from core import companion, companion_tokens, http_guard
from features.ui import app as ui_app


def _sc(
    method: str, path: str, host: str, peer: str, *,
    scheme: str = "http", headers: list[tuple[bytes, bytes]] | None = None,
) -> tuple[Scope, dict[bytes, bytes]]:
    hdrs: list[tuple[bytes, bytes]] = [(b"host", host.encode("latin-1")), *(headers or [])]
    sc: Scope = {"type": "http", "scheme": scheme, "method": method, "path": path, "headers": hdrs, "client": (peer, 54321)}
    hm, _ = http_guard.collect_headers(sc)
    return sc, hm


def test_f05_cleartext_lan_blocked_and_https_proxy_or_direct_tls_enforced(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    monkeypatch.delenv("REALM_COMPANION_PUBLIC_URL", raising=False)
    monkeypatch.delenv("REALM_COMPANION_TLS_CERT", raising=False)
    monkeypatch.delenv("REALM_COMPANION_TLS_KEY", raising=False)
    monkeypatch.delenv("REALM_COMPANION_TRUSTED_PROXIES", raising=False)
    (tmp_path / "workspace.json").write_text(json.dumps({"mobile_companion_enabled": True}), encoding="utf-8")

    # No TLS => never emits cleartext LAN pairing QR
    st_plain = companion.build_companion_status(tmp_path, port=8000)
    assert st_plain["transport_mode"] == "loopback_only" and st_plain["qr_svg"] == "" and st_plain["pairing_url"] == ""

    # Attack: cleartext HTTP from LAN on shell, pair, and API (even with valid cookie) -> 403
    cookie = companion.sign_session_cookie(tmp_path)
    for method, path, extra in (
        ("GET", "/companion", []),
        ("POST", "/api/companion/pair", [(b"content-type", b"application/json")]),
        ("GET", "/api/memory", [(b"cookie", f"{companion.COOKIE_NAME}={cookie}".encode())]),
    ):
        sc, hm = _sc(method, path, "192.168.1.10:8000", "192.168.1.44", scheme="http", headers=extra)
        res = http_guard.validate_local_request(sc, hm, False)
        assert res is not None and res[0] == 403

    # Attack: spoofed X-Forwarded-Proto: https from untrusted LAN peer -> 403
    sc_spoof, hm_spoof = _sc("GET", "/companion", "192.168.1.10:8000", "192.168.1.44", scheme="http", headers=[(b"x-forwarded-proto", b"https")])
    res_spoof = http_guard.validate_local_request(sc_spoof, hm_spoof, False)
    assert res_spoof is not None and res_spoof[0] == 403

    # Attack: non-HTTPS Origin on Companion mutation -> 403
    sc_orig, hm_orig = _sc(
        "POST", "/api/channels/capture", "100.64.0.9:8443", "100.64.0.22", scheme="https",
        headers=[(b"origin", b"http://100.64.0.9:8443"), (b"cookie", f"{companion.COOKIE_NAME}={cookie}".encode()), (b"content-type", b"application/json")],
    )
    res_orig = http_guard.validate_local_request(sc_orig, hm_orig, False)
    assert res_orig is not None and res_orig[0] == 403

    # Legitimate: trusted HTTPS reverse proxy (e.g. Tailscale Serve on loopback) sets Secure cookie + HSTS
    monkeypatch.setenv("REALM_COMPANION_PUBLIC_URL", "https://realm-mac.ts.net")
    sc_px, hm_px = _sc("GET", "/companion", "realm-mac.ts.net", "127.0.0.1", scheme="http", headers=[(b"x-forwarded-proto", b"https")])
    assert http_guard.validate_local_request(sc_px, hm_px, False) is None

    tok = companion.load_or_create_secrets(tmp_path)["pairing_token"]
    client = TestClient(ui_app._build_local_app(), base_url="https://100.64.0.9:8443")
    pair_r = client.post("/api/companion/pair", json={"token": tok}, headers={"host": "100.64.0.9:8443", "origin": "https://100.64.0.9:8443"})
    assert pair_r.status_code == 200
    set_cookie = pair_r.headers.get("set-cookie", "").lower()
    assert "secure" in set_cookie and "httponly" in set_cookie and "samesite=strict" in set_cookie
    assert "max-age=" in pair_r.headers.get("strict-transport-security", "").lower()


def test_f06_server_enforced_session_expiry_tamper_and_per_session_logout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    (tmp_path / "workspace.json").write_text(json.dumps({"mobile_companion_enabled": True}), encoding="utf-8")

    t0 = 1_750_000_000.0
    cookie = companion.sign_session_cookie(tmp_path, now=t0, ttl_seconds=3600)
    assert cookie.startswith("v2.")

    # Valid just before expiry; rejected at & after expiry
    assert companion.verify_session_cookie(tmp_path, cookie, now=t0 + 3599) is True
    assert companion.verify_session_cookie(tmp_path, cookie, now=t0 + 3600) is False
    assert companion.verify_session_cookie(tmp_path, cookie, now=t0 + 3601) is False

    # Future iat beyond clock skew rejected; tampered exp or signature rejected; legacy v1 rejected
    future_cookie = companion.sign_session_cookie(tmp_path, now=t0 + 5000, ttl_seconds=3600)
    assert companion.verify_session_cookie(tmp_path, future_cookie, now=t0) is False
    parts = cookie.split(".")
    tampered_exp = ".".join([parts[0], parts[1], parts[2], str(int(parts[3]) + 9999), parts[4]])
    assert companion.verify_session_cookie(tmp_path, tampered_exp, now=t0 + 10) is False
    assert companion.verify_session_cookie(tmp_path, "legacy_nonce.deadbeef", now=t0 + 10) is False

    # Logout revokes only the logged-out session server-side (replay -> 401), keeping other sessions valid
    now_cur = time.time()
    c1 = companion.sign_session_cookie(tmp_path, now=now_cur, ttl_seconds=3600)
    c2 = companion.sign_session_cookie(tmp_path, now=now_cur, ttl_seconds=3600)
    client = TestClient(ui_app._build_local_app(), base_url="https://100.64.0.9:8443")
    lo = client.post("/api/companion/logout", headers={"host": "100.64.0.9:8443", "origin": "https://100.64.0.9:8443", "cookie": f"{companion.COOKIE_NAME}={c1}"})
    assert lo.status_code == 200
    assert companion.verify_session_cookie(tmp_path, c1) is False
    assert companion.verify_session_cookie(tmp_path, c2) is True
    # Replaying logged-out cookie against allowed API fails with 401
    sc_rep, hm_rep = _sc("GET", "/api/memory", "100.64.0.9:8443", "100.64.0.22", scheme="https", headers=[(b"cookie", f"{companion.COOKIE_NAME}={c1}".encode())])
    res_rep = http_guard.validate_local_request(sc_rep, hm_rep, False)
    assert res_rep is not None and res_rep[0] == 401

    # Rotating secrets revokes all remaining sessions (c2)
    companion_tokens.rotate_secrets(tmp_path)
    assert companion.verify_session_cookie(tmp_path, c2) is False


def test_logout_authenticates_sessions_and_does_not_evict_live_revocations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(companion_tokens, "_MAX_REVOKED", 1)
    first = companion.sign_session_cookie(tmp_path)
    second = companion.sign_session_cookie(tmp_path)
    assert companion.revoke_session_cookie(tmp_path, first)
    state = tmp_path / ".companion_secrets.json"
    before = state.read_bytes()
    invalid = second[:-1] + ("1" if second[-1] == "0" else "0")
    assert not companion.revoke_session_cookie(tmp_path, invalid)
    assert state.read_bytes() == before
    assert not companion.verify_session_cookie(tmp_path, first)
    assert companion.verify_session_cookie(tmp_path, second)
    assert companion.revoke_session_cookie(tmp_path, second)
    assert not companion.verify_session_cookie(tmp_path, first)
    assert not companion.verify_session_cookie(tmp_path, second)
    assert companion.verify_session_cookie(tmp_path, companion.sign_session_cookie(tmp_path))
