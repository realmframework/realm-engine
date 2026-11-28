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

_PATH = "/_realm_desktop_access"
_BOOTSTRAP_PAGE = """<!doctype html><meta charset=utf-8><title>Open REALM Engine</title>
<p id="status">Opening REALM Engine…</p>
<script>
const key = location.hash.slice(1);
history.replaceState(null, "", location.pathname);
const status = document.getElementById("status");
if (!key) status.textContent = "Open REALM Engine from its desktop launcher.";
else fetch(location.pathname, {method: "POST", body: key}).then(response => {
  if (response.ok) location.replace("/");
  else status.textContent = "Open REALM Engine again from its desktop launcher.";
}).catch(() => { status.textContent = "The REALM Engine desktop server is unavailable."; });
</script>"""
_PRIVATE_HEADERS = {
    "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
    "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'",
}


def protect_desktop(app: ASGIApp, port: int) -> tuple[ASGIApp, str, str]:
    """Return an authenticated app, owner bootstrap URL, and private smoke-test cookie."""
    host = f"127.0.0.1:{port}"
    origin = f"http://{host}"
    companion_host = urlsplit(configured_public_url()).netloc.lower()
    bootstrap, credential = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    cookie = f"realm_desktop_{port}"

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
            # Existing companion middleware still authenticates the explicitly configured HTTPS proxy.
            await app(scope, receive, send)
            return
        if not duplicate and request_host == host and is_loopback_peer(scope):
            request = Request(scope, receive)
            if request.url.path == _PATH:
                response = await _bootstrap(request, origin, bootstrap, cookie, credential)
                await response(scope, receive, send)
                return
            value = request.cookies.get(cookie, "")
            if value.isascii() and hmac.compare_digest(value, credential):
                await app(scope, receive, send)
                return
        await JSONResponse({"detail": "Open REALM Engine from its desktop launcher."}, status_code=401, headers=_PRIVATE_HEADERS)(scope, receive, send)

    return desktop, f"{origin}{_PATH}#{bootstrap}", f"{cookie}={credential}"


async def _bootstrap(request: Request, origin: str, key: str, cookie: str, credential: str) -> Response:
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
                response = Response(status_code=204, headers=_PRIVATE_HEADERS)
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
