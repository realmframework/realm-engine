"""Security & functional tests for Opt-In Private LAN / Tailscale Mobile Companion & QR SVG."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from starlette.types import Scope

from core import companion, http_guard, qr_svg


def _scope(path: str, host: str, peer: str = "192.168.1.44", method: str = "GET", extra_headers: list[tuple[bytes, bytes]] | None = None) -> tuple[Scope, dict[bytes, bytes]]:
    hdrs: list[tuple[bytes, bytes]] = [(b"host", host.encode("latin-1")), *(extra_headers or [])]
    sc: Scope = {"type": "http", "method": method, "path": path, "headers": hdrs, "client": (peer, 54321)}
    hmap, _ = http_guard.collect_headers(sc)
    return sc, hmap


def test_qr_svg_renders_scannable_square_svg() -> None:
    svg = qr_svg.render_qr_svg("http://192.168.1.10:8000/companion#pair=abc123XYZ")
    assert svg.startswith("<svg ") and svg.endswith("</svg>")
    assert '<rect ' in svg
    assert 'viewBox="0 0 ' in svg


def test_private_lan_and_tailscale_ip_classifier() -> None:
    for ok in ("127.0.0.1", "localhost", "::1", "192.168.1.5", "10.0.0.42", "172.16.0.9", "100.64.0.12", "100.127.255.254"):
        assert companion.is_private_lan_or_tailscale_ip(ok) is True
    for bad in ("8.8.8.8", "1.1.1.1", "203.0.113.5", "evil.com", ""):
        assert companion.is_private_lan_or_tailscale_ip(bad) is False


def test_companion_off_by_default_blocks_lan_host(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    assert companion.is_companion_enabled(tmp_path) is False
    sc, hmap = _scope("/companion", "192.168.1.10:8000", peer="192.168.1.44")
    res = http_guard.validate_local_request(sc, hmap, has_dup=False)
    assert res is not None and res[0] == 403


def test_companion_on_enforces_lan_only_cookie_auth_and_rotation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    (tmp_path / "workspace.json").write_text(json.dumps({"mobile_companion_enabled": True}), encoding="utf-8")
    assert companion.is_companion_enabled(tmp_path) is True

    status = companion.build_companion_status(tmp_path, port=8765)
    assert status["enabled"] is True
    assert str(status["qr_svg"]).startswith("<svg ")
    tok = str(status["pairing_token"])
    assert companion.verify_pairing_token(tmp_path, tok) is True

    sec_file = tmp_path / ".companion_secrets.json"
    if os.name != "nt":
        assert (sec_file.stat().st_mode & 0o777) == 0o600

    # Public WAN peer is ALWAYS 403 even when Companion is ON
    sc_wan, h_wan = _scope("/companion", "192.168.1.10:8000", peer="8.8.8.8")
    res_wan = http_guard.validate_local_request(sc_wan, h_wan, has_dup=False)
    assert res_wan is not None and res_wan[0] == 403

    # Open companion shell allowed on private LAN
    sc_open, h_open = _scope("/companion", "192.168.1.10:8000", peer="192.168.1.44")
    assert http_guard.validate_local_request(sc_open, h_open, has_dup=False) is None

    # Unpaired API call rejected with 401
    sc_unauth, h_unauth = _scope("/api/memory", "192.168.1.10:8000", peer="192.168.1.44")
    res_unauth = http_guard.validate_local_request(sc_unauth, h_unauth, has_dup=False)
    assert res_unauth is not None and res_unauth[0] == 401

    # Valid signed cookie allows Tailscale peer API access
    cookie_val = companion.sign_session_cookie(tmp_path)
    sc_ok, h_ok = _scope("/api/memory", "100.64.0.9:8000", peer="100.64.0.22", extra_headers=[(b"cookie", f"{companion.COOKIE_NAME}={cookie_val}".encode())])
    assert http_guard.validate_local_request(sc_ok, h_ok, has_dup=False) is None

    # Cross-origin mutation on LAN blocked with 403
    sc_csrf, h_csrf = _scope(
        "/api/channels/capture", "192.168.1.10:8000", peer="192.168.1.44", method="POST",
        extra_headers=[(b"origin", b"http://evil.local"), (b"cookie", f"{companion.COOKIE_NAME}={cookie_val}".encode())],
    )
    res_csrf = http_guard.validate_local_request(sc_csrf, h_csrf, has_dup=False)
    assert res_csrf is not None and res_csrf[0] == 403

    # Rotating secrets immediately revokes previous cookie & token
    companion.rotate_secrets(tmp_path)
    assert companion.verify_session_cookie(tmp_path, cookie_val) is False
    assert companion.verify_pairing_token(tmp_path, tok) is False
    res_rev = http_guard.validate_local_request(sc_ok, h_ok, has_dup=False)
    assert res_rev is not None and res_rev[0] == 401


def test_companion_blocked_by_admin_strict_local_policy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    (tmp_path / "workspace.json").write_text(json.dumps({"mobile_companion_enabled": True}), encoding="utf-8")
    (tmp_path / "policy.json").write_text(json.dumps({"enforce_local_only": True}), encoding="utf-8")
    assert companion.is_companion_enabled(tmp_path) is False
