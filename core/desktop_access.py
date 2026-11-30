"""Authenticate desktop admin connections with per-launch credentials."""

import hmac
import html
import importlib
import secrets
import sys
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, Response
from starlette.types import ASGIApp, Receive, Scope, Send

from core.companion_transport import configured_public_url
from core.http_guard import collect_headers, is_loopback_peer
from core.net_security import is_loopback_ip

_PATH = "/_realm_desktop_access"
_TOKEN_HEADER = "X-Realm-Desktop-Token"
_BROWSER_NATIVE_GET_EXACT = frozenset({
    "/api/browser/stream", "/api/workspace/logo", "/api/finance/export.csv",
    "/api/health/calendar.ics", "/api/health/export.csv", "/api/health/summary.md",
    "/api/impact/timesheet.csv", "/api/work-board/calendar.ics",
    "/api/requirements/srs.md", "/api/requirements/acceptance.feature", "/api/requirements/traceability.csv",
    "/api/seo/llms.txt", "/api/seo/report.md", "/api/compliance/audit-log/export",
})
_BOOTSTRAP_PAGE = """<!doctype html><meta charset=utf-8><title>Open REALM Engine</title>
<p id="status">Opening REALM Engine…</p>
<script>
const key = location.hash.slice(1);
history.replaceState(null, "", location.pathname);
const status = document.getElementById("status");
if (!key) status.textContent = "Open REALM Engine from its desktop launcher.";
else fetch(location.pathname, {method: "POST", body: key}).then(response => {
  if (response.ok) {
    const tok = response.headers.get("X-Realm-Desktop-Token") || "";
    if (tok) try { sessionStorage.setItem("realm_desktop_token", tok); } catch (_) {}
    location.replace("/");
  } else status.textContent = "Open REALM Engine again from its desktop launcher.";
}).catch(() => { status.textContent = "The REALM Engine desktop server is unavailable."; });
</script>"""
_PRIVATE_HEADERS = {
    "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
    "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'",
}


def _is_browser_native_get(path: str) -> bool:
    if path in _BROWSER_NATIVE_GET_EXACT or path.startswith(("/api/social/media/", "/api/social/exports/")):
        return True
    return (path.startswith("/api/finance/invoices/") and path.endswith("/pdf")) or (path.startswith("/api/social/posts/") and path.endswith("/export-pack"))


def protect_desktop(app: ASGIApp, port: int) -> tuple[ASGIApp, str, str]:
    """Return an authenticated app, owner bootstrap URL, and private smoke-test cookie."""
    host = f"127.0.0.1:{port}"
    origin = f"http://{host}"
    pub = urlsplit(configured_public_url())
    pub_hostname = (pub.hostname or "").strip("[]").lower().rstrip(".")
    companion_host = pub.netloc.lower() if (pub.netloc and pub_hostname and pub_hostname != "localhost" and not is_loopback_ip(pub_hostname)) else ""
    bootstrap, credential, api_token = secrets.token_urlsafe(32), secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    cookie = "realm_desktop"

    async def desktop(scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await app(scope, receive, send)
            return
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        headers, duplicate = collect_headers(scope)
        request_host = headers.get(b"host", b"").decode("latin1").lower()
        if not duplicate and companion_host and request_host == companion_host and request_host != host:
            # Pin Companion proxy traffic to Companion-only allowlist; never allow local admin access.
            await app({**scope, "realm_companion_listener": True}, receive, send)
            return
        if not duplicate and request_host == host and is_loopback_peer(scope):
            request = Request(scope, receive)
            if request.url.path == _PATH:
                response = await _bootstrap(request, origin, bootstrap, cookie, credential, api_token)
                await response(scope, receive, send)
                return
            value = request.cookies.get(cookie, "")
            if value.isascii() and hmac.compare_digest(value, credential):
                path, method = request.url.path, request.method.upper()
                if path.startswith(("/api/", "/v1/")) and not (method == "GET" and _is_browser_native_get(path)):
                    supplied_tok = request.headers.get(_TOKEN_HEADER, "")
                    if not (supplied_tok.isascii() and hmac.compare_digest(supplied_tok, api_token)):
                        await JSONResponse({"detail": "Open REALM Engine from its desktop launcher."}, status_code=401, headers=_PRIVATE_HEADERS)(scope, receive, send)
                        return
                await app(scope, receive, send)
                return
        await JSONResponse({"detail": "Open REALM Engine from its desktop launcher."}, status_code=401, headers=_PRIVATE_HEADERS)(scope, receive, send)

    return desktop, f"{origin}{_PATH}#{bootstrap}", f"{cookie}={credential}"


async def _bootstrap(request: Request, origin: str, key: str, cookie: str, credential: str, api_token: str) -> Response:
    if request.method == "GET":
        return HTMLResponse(_BOOTSTRAP_PAGE, headers=_PRIVATE_HEADERS)
    if request.method == "POST" and request.headers.get("origin") in {None, origin}:
        supplied = bytearray()
        async for chunk in request.stream():
            if len(supplied) + len(chunk) > 64:
                break
            supplied.extend(chunk)
        else:
            if hmac.compare_digest(supplied, key.encode("ascii")):
                response = Response(status_code=204, headers={**_PRIVATE_HEADERS, _TOKEN_HEADER: api_token})
                response.set_cookie(cookie, credential, httponly=True, samesite="strict")
                return response
    return Response(status_code=403, headers=_PRIVATE_HEADERS)


def prepare_browser_handoff(url: str) -> tuple[str, TemporaryDirectory[str] | None]:
    """Keep the bootstrap credential out of external browser process arguments."""
    parsed = urlsplit(url)
    if parsed.path != _PATH or parsed.hostname != "127.0.0.1" or not parsed.fragment:
        return url, None
    temporary = TemporaryDirectory(prefix="realm-desktop-")
    page = Path(temporary.name) / "open.html"
    try:
        page.write_text('<!doctype html><meta name="referrer" content="no-referrer"><meta http-equiv="refresh" content="0;url=' + html.escape(url, quote=True) + '"><title>Open REALM Engine</title>', encoding="utf-8")
    except OSError:
        temporary.cleanup()
        raise
    return page.as_uri(), temporary


def observe_macos_quit(cleanup: Callable[[], None], on_quit: Callable[[], None] | None) -> Callable[[], None] | None:
    """Run cleanup once Cocoa commits to Quit, even if the event loop never returns."""
    if sys.platform != "darwin":
        return None
    appkit = importlib.import_module("AppKit")
    center = importlib.import_module("Foundation").NSNotificationCenter.defaultCenter()

    def quit_app(_notification: object) -> None:
        with suppress(OSError):
            cleanup()
        if on_quit is not None:
            on_quit()

    observer = center.addObserverForName_object_queue_usingBlock_(appkit.NSApplicationWillTerminateNotification, None, None, quit_app)
    return lambda: center.removeObserver_(observer)
