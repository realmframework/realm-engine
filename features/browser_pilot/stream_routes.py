"""Desktop-only live viewport and its fallback for delayed video frames."""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from features.browser_pilot import cdp_ws, session, stream, tabs_cdp


def build_router(is_local_only: Callable[[], bool]) -> APIRouter:
    router = APIRouter()

    def require_browser() -> None:
        if is_local_only():
            raise HTTPException(status_code=403, detail="Built-In Browser is blocked while Local-Only Lock is ON.")

    @router.get("/stream")
    async def stream_viewport(request: Request) -> StreamingResponse:
        require_browser()
        return StreamingResponse(stream.sse_screencast(request), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @router.get("/frame")
    def capture_frame(tab_id: Annotated[str, Query(min_length=4, max_length=40)]) -> dict[str, str]:
        require_browser()
        address, width, height, dpr = session.active_stream_target(tab_id)
        if not address:
            raise HTTPException(status_code=409, detail="The browser tab is no longer active.")
        clip = tabs_cdp.screenshot_clip({"viewport_w": width, "viewport_h": height, "dpr": dpr})
        try:
            frames = cdp_ws.cdp_send_batch(address, [("Page.captureScreenshot", {"format": "jpeg", "quality": 84, "clip": clip})], timeout=2.0)
        except (OSError, RuntimeError) as exc:
            raise HTTPException(status_code=503, detail="The browser preview is unavailable.") from exc
        require_browser()
        if session.active_stream_target(tab_id)[0] != address:
            raise HTTPException(status_code=409, detail="The browser tab changed.")
        return {"data": str(frames[0].get("data") or "")}

    return router
