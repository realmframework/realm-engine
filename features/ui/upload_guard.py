"""Bound transport bodies, local Host/CSRF guards, audio uploads, and security headers."""

from collections.abc import Callable

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.datastructures import UploadFile
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from core import companion
from core.http_guard import (
    collect_headers,
    peer_host_from_scope,
    security_headers_for,
    validate_local_request,
)

MAX_UPLOAD_BYTES, MAX_AUDIO_BYTES, MAX_BATCH_BYTES = 15 * 1024 * 1024, 25 * 1024 * 1024, 64 * 1024 * 1024
MAX_DEFAULT_BODY_BYTES, MAX_PUBLIC_ASK_BYTES, MAX_LOGO_BODY_BYTES = 2 * 1024 * 1024, 64 * 1024, 3 * 1024 * 1024
SIZE_MESSAGE = "Each file must be 15 MB (15 MiB) or smaller. Upload a smaller file."


def check_file_size(raw: bytes) -> bytes:
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=SIZE_MESSAGE)
    return raw


async def read_file(file: UploadFile) -> bytes:
    if file.size is not None and file.size > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=SIZE_MESSAGE)
    return check_file_size(await file.read(MAX_UPLOAD_BYTES + 1))


async def read_upload(request: Request, decode: Callable[..., tuple[list[tuple[str, bytes]], str | None]]) -> tuple[list[tuple[str, bytes]], str | None, object, object, object, list[str], bool]:
    if "application/json" in request.headers.get("content-type", ""):
        body = await request.json()
        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="Provide a JSON object")
        try:
            files, tags = decode(body)
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=400, detail="Invalid upload content") from exc
        for _, raw in files:
            check_file_size(raw)
        return files, tags, body.get("anonymize"), body.get("subfolder", ""), body.get("area"), [], False
    form = await request.form()
    try:
        uploads = [f for f in (*form.getlist("files"), *form.getlist("file")) if isinstance(f, UploadFile)]
        files = [(f.filename or "", await read_file(f)) for f in uploads]
        anonymize = str(form["anonymize"]).lower() not in ("false", "0", "no") if "anonymize" in form else None
        rel_paths = [str(v) for v in form.getlist("relative_paths")]
        skip_unsupported = str(form.get("skip_unsupported", "")).lower() in ("true", "1", "yes")
        return files, str(form["tags"]) if form.get("tags") else None, anonymize, str(form.get("subfolder", "")), form.get("area"), rel_paths, skip_unsupported
    finally:
        await form.close()


def _path_limit(path: str) -> tuple[int, str]:
    if path == "/api/social/media/upload":
        return 125 * 1024 * 1024, "Media clip must be 120 MiB or smaller."
    if path == "/api/backup/import":
        return MAX_BATCH_BYTES + 1024 * 1024, "Backup ZIP must be 64 MiB or smaller (65 MiB including request framing)."
    if path == "/api/health/import":
        return 51 * 1024 * 1024, "Health import must be 50 MiB or smaller."
    if path == "/api/audio/transcribe":
        return MAX_AUDIO_BYTES, "Audio upload must be 25 MiB or smaller."
    if path == "/api/upload":
        return MAX_BATCH_BYTES, SIZE_MESSAGE
    if path == "/api/anonymize/preview" or (path.startswith("/api/chats/") and path.endswith("/attach")):
        return MAX_UPLOAD_BYTES * 2, SIZE_MESSAGE
    if path == "/api/workspace/logo":
        return MAX_LOGO_BODY_BYTES, "Logo image must be 2 MB or smaller."
    if path == "/api/public/ask":
        return MAX_PUBLIC_ASK_BYTES, "Request body is too large."
    return MAX_DEFAULT_BODY_BYTES, "Request body exceeds the 2 MiB limit."


def _build_guard(app: ASGIApp, *, local_mode: bool) -> ASGIApp:
    async def bounded(scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await app(scope, receive, send)
            return

        path = str(scope.get("path", ""))
        headers, has_dup = collect_headers(scope)
        is_https = companion.is_secure_transport(scope, headers, peer_host_from_scope(scope))
        sec_headers = security_headers_for(path, local_mode=local_mode, is_https=is_https)

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                existing = list(message.get("headers", []))
                present = {k.lower() for k, _ in existing}
                for key, val in sec_headers:
                    if key not in present:
                        existing.append((key, val))
                message = {**message, "headers": existing}
            await send(message)

        if local_mode and (denied := validate_local_request(scope, headers, has_dup)):
            await JSONResponse({"detail": denied[1]}, status_code=denied[0])(scope, receive, send_with_headers)
            return
        if has_dup:
            await JSONResponse({"detail": "Duplicate security-sensitive header rejected."}, status_code=400)(scope, receive, send_with_headers)
            return
        maximum, message_text = _path_limit(path)
        try:
            declared = int(headers.get(b"content-length", b"0"))
        except ValueError:
            declared = 0
        if declared > maximum:
            await JSONResponse({"detail": message_text + " Combined request limit exceeded."}, status_code=413)(scope, receive, send_with_headers)
            return
        total = 0

        async def limited_receive() -> Message:
            nonlocal total
            message = await receive()
            total += len(message.get("body", b""))
            if total > maximum:
                raise HTTPException(status_code=413, detail=message_text + " Combined request is too large.")
            return message

        await app(scope, limited_receive, send_with_headers)

    return bounded


def upload_body_guard(app: ASGIApp) -> ASGIApp:
    return _build_guard(app, local_mode=True)


def public_body_guard(app: ASGIApp) -> ASGIApp:
    return _build_guard(app, local_mode=False)
