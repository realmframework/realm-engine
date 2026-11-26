"""Verify that owner history controls preserve bookmarks and workspace isolation."""

from pathlib import Path

from fastapi.testclient import TestClient

from core.browser_contracts import (
    BrowserBookmark,
    BrowserHistoryItem,
    BrowserPilotState,
)
from core.json_store import area_store_path, load_model_json, save_model_json


def test_delete_visits_is_whole_workspace_scoped(area_client: TestClient, tmp_path: Path) -> None:
    keep = BrowserHistoryItem(url="https://example.org/keep", title="Keep")
    remove = BrowserHistoryItem(url="https://example.org/remove#details", title="Remove")
    bookmark = BrowserBookmark(id="bm_sample", url=remove.url, title="Still bookmarked")
    paths = [area_store_path(area, "browser_pilot.json", tmp_path) for area in ("knowledge_base", "other")]
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
        save_model_json(BrowserPilotState(history=[keep, remove], bookmarks=[bookmark]), path, BrowserPilotState)

    payload = {"url": remove.url}
    headers = {"x-knowledge-area": "knowledge_base"}
    assert area_client.post("/api/browser/history/remove", json=payload, headers={"sec-fetch-site": "cross-site"}).status_code == 403
    assert area_client.delete("/api/browser/history", headers={"x-knowledge-area": "other"}).status_code == 409
    assert area_client.post("/api/browser/history/remove", json={}).status_code == 422
    for _ in range(2):
        removed = area_client.post("/api/browser/history/remove", json=payload, headers=headers)
        assert removed.status_code == 200
        assert removed.json() == [keep.model_dump()]
    assert area_client.get("/api/browser").json()["history"] == [keep.model_dump()]
    assert area_client.delete("/api/browser/history", headers=headers).json() == []
    assert load_model_json(paths[0], BrowserPilotState, BrowserPilotState) == BrowserPilotState(bookmarks=[bookmark])
    assert load_model_json(paths[1], BrowserPilotState, BrowserPilotState).history == [keep, remove]
