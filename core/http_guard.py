"""HTTP security headers and peer-authoritative loopback Host/Origin/Referer/Sec-Fetch-Site/CSRF guards."""

import os
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.types import Scope

from core import companion
from core.net_security import is_loopback_ip, parse_ip

_LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_MUTATING_METHODS = frozenset({"POST", "PUT", "DELETE", "PATCH"})
_UNIQUE_HEADERS = (b"host", b"origin", b"sec-fetch-site", b"content-length", b"x-forwarded-for", b"x-forwarded-host", b"x-forwarded-proto", b"forwarded")
_ADMIN_BLOCKED_FORWARDED = (b"x-forwarded-for", b"x-forwarded-host", b"x-forwarded-proto", b"forwarded")
_MULTIPART_PATHS = frozenset({
    "/api/upload", "/api/backup/import", "/api/workspace/logo", "/api/anonymize/preview",
    "/api/audio/transcribe", "/api/creator-packs/inspect", "/api/creator-packs/import",
    "/api/health/import", "/api/social/media/upload",
})
_BASE_HEADERS = ((b"x-content-type-options", b"nosniff"), (b"x-frame-options", b"DENY"), (b"referrer-policy", b"no-referrer"))
_LOCAL_EMBED_BASE_HEADERS = ((b"x-content-type-options", b"nosniff"), (b"x-frame-options", b"SAMEORIGIN"), (b"referrer-policy", b"no-referrer"))
_LOCAL_CSP = (
    b"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
    b"img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'; font-src 'self' data:; "
    b"object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
)
_LOCAL_UI_CSP = (
    b"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
    b"img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'; font-src 'self' data:; "
    b"frame-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'; form-action 'self'"
)
_LOCAL_EXTRA_HEADERS = ((b"content-security-policy", _LOCAL_CSP), (b"cross-origin-resource-policy", b"same-origin"), (b"cross-origin-opener-policy", b"same-origin"))
_LOCAL_UI_EXTRA_HEADERS = ((b"content-security-policy", _LOCAL_UI_CSP), (b"cross-origin-resource-policy", b"same-origin"), (b"cross-origin-opener-policy", b"same-origin"))


def collect_headers(scope: Scope) -> tuple[dict[bytes, bytes], bool]:
    """Build lowercase header map and flag duplicate security-sensitive or forwarding headers."""
    grouped: dict[bytes, list[bytes]] = {}
    for key, val in scope.get("headers", []):
        grouped.setdefault(key.lower(), []).append(val)
    return {k: vals[0] for k, vals in grouped.items()}, any(len(grouped.get(k, [])) > 1 for k in _UNIQUE_HEADERS)


def peer_host_from_scope(scope: Scope) -> str:
    client = scope.get("client")
    return str(client[0]).strip() if client and isinstance(client, (tuple, list)) and client[0] else ""


def is_loopback_peer(scope: Scope) -> bool:
    """Return True strictly for genuine loopback TCP peers (or pytest TestClient)."""
    peer = peer_host_from_scope(scope)
    if not peer:
        return False
    return True if (peer == "testclient" and os.environ.get("PYTEST_CURRENT_TEST")) else is_loopback_ip(peer)


def _is_multipart_allowed(path: str) -> bool:
    return path in _MULTIPART_PATHS or (path.startswith("/api/chats/") and path.endswith("/attach"))


def _origin_matches_local(raw: str, raw_host: str, is_testclient: bool) -> bool:
    if raw.lower() == "null":
        return False
    parsed = urlparse(raw)
    orig_host = (parsed.hostname or "").strip("[]").lower()
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or (raw_host and parsed.netloc.lower() != raw_host):
        return False
    return orig_host in _LOCAL_HOSTS or (is_testclient and orig_host == "testserver")


def validate_local_request(scope: Scope, headers: dict[bytes, bytes], has_dup: bool) -> tuple[int, str] | None:
    """Enforce peer-authoritative loopback identity, Host/Origin/Referer/Sec-Fetch-Site & CSRF guards."""
    if has_dup:
        return 400, "Duplicate security-sensitive header rejected."
    peer = peer_host_from_scope(scope)
    is_testclient = bool(peer == "testclient" and os.environ.get("PYTEST_CURRENT_TEST"))
    if not peer or (not is_testclient and parse_ip(peer) is None):
        return 403, "Missing or invalid client peer address."
    raw_host = headers.get(b"host", b"").decode("latin-1").strip().lower()
    if not raw_host:
        return 403, "Missing Host header for local server."
    parsed_host = urlparse(f"http://{raw_host}")
    try:
        _ = parsed_host.port
    except ValueError:
        return 403, "Invalid Host header for local server."
    host_name = (parsed_host.hostname or "").strip("[]").lower()
    if parsed_host.username or parsed_host.password or parsed_host.path or parsed_host.query or parsed_host.fragment:
        return 403, "Invalid Host header for local server."
    if scope.get("realm_companion_listener"):
        return companion.validate_companion_request(scope, headers, host_name, raw_host, peer_ip=peer)
    peer_loopback = is_testclient or is_loopback_ip(peer)
    is_local_host = host_name in _LOCAL_HOSTS or (is_testclient and host_name == "testserver")
    if not peer_loopback:
        if is_local_host or host_name == "testserver":
            return 403, "Non-loopback peer cannot use a loopback Host header."
        return companion.validate_companion_request(scope, headers, host_name, raw_host, peer_ip=peer)
    if not is_local_host:
        return companion.validate_companion_request(scope, headers, host_name, raw_host, peer_ip=peer)
    if any(k in headers for k in _ADMIN_BLOCKED_FORWARDED):
        return 403, "Forwarded headers are not permitted on local admin routes."
    path, method = str(scope.get("path", "")), str(scope.get("method", "GET")).upper()
    sec_fetch = headers.get(b"sec-fetch-site", b"").decode("latin-1").strip().lower()
    if sec_fetch and sec_fetch not in {"same-origin", "none"} and (method in _MUTATING_METHODS or path.startswith(("/api/", "/v1/"))):
        return 403, "Cross-origin requests to the local server are blocked."
    if method not in _MUTATING_METHODS:
        return None
    if sec_fetch and sec_fetch not in {"same-origin", "none"}:
        return 403, "Cross-origin requests to the local server are blocked."
    if raw_origin := headers.get(b"origin", b"").decode("latin-1").strip():
        if not _origin_matches_local(raw_origin, raw_host, is_testclient):
            return 403, "Cross-origin requests to the local server are blocked."
    elif raw_referer := headers.get(b"referer", b"").decode("latin-1").strip():
        if not _origin_matches_local(raw_referer, raw_host, is_testclient):
            return 403, "Cross-origin Referer on local mutation blocked."
    if path.startswith(("/api/", "/v1/")):
        ctype = headers.get(b"content-type", b"").decode("latin-1").split(";", 1)[0].strip().lower()
        if ctype in {"text/plain", "application/x-www-form-urlencoded"} or (ctype == "multipart/form-data" and not _is_multipart_allowed(path)):
            return 415, "Unsupported Content-Type for API request."
    return None


def security_headers_for(path: str, *, local_mode: bool, is_https: bool = False) -> tuple[tuple[bytes, bytes], ...]:
    """Return baseline security headers plus CSP/CORP/COOP and HSTS on HTTPS."""
    hsts = ((b"strict-transport-security", b"max-age=31536000"),) if is_https else ()
    if not local_mode:
        return _BASE_HEADERS + hsts
    if path == "/":
        return _LOCAL_EMBED_BASE_HEADERS + _LOCAL_UI_EXTRA_HEADERS + hsts
    extra = ((b"cache-control", b"no-store"),) if path.startswith(("/api/", "/v1/")) else ()
    return _BASE_HEADERS + _LOCAL_EXTRA_HEADERS + extra + hsts


def install_safe_error_handlers(app: FastAPI) -> None:
    """Register 422 and 500 handlers that never echo raw secrets, inputs, or stack traces."""
    async def _validation_error(_req: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": [{"loc": e.get("loc"), "msg": e.get("msg"), "type": e.get("type")} for e in exc.errors()[:12]]})
    async def _unhandled_error(_req: Request, _exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})
    app.add_exception_handler(RequestValidationError, _validation_error)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _unhandled_error)
