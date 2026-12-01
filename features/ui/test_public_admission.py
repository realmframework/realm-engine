"""Public work is bounded before retrieval and credential documents never enter the snapshot."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core.contracts import TutorResponse
from features.ui import app, public_admission


def test_renamed_legacy_credential_store_is_excluded_from_every_public_view(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    area = tmp_path / "published"
    area.mkdir()
    (area / "guide.md").write_text("# Cycling Guide\n\n## Getting started\nA safe route through town.", encoding="utf-8")
    (area / "renamed.md").write_text('# Imported artifact\n\n## Lines 1–3\n```json\n{\n  "custom": "fixture-only-private-value"\n}\n```\n', encoding="utf-8")
    monkeypatch.setenv("REALM_PUBLIC_AREAS", "published")
    monkeypatch.setattr(app, "run_tutor", lambda *_a, **_kw: TutorResponse(answer="A safe route.", cited_titles=[], knowledge_gap_detected=False, recommended_topics=[]))
    client = TestClient(app.build_public_app(data_dir=tmp_path))
    assert client.get("/api/public/meta").json()["doc_count"] == 1
    responses = [
        client.get("/api/public/graph"),
        client.get("/api/public/search", params={"q": "cycling and imported artifact"}),
        client.post("/api/public/ask", json={"query": "cycling and imported artifact"}),
    ]
    for response in responses:
        assert response.status_code == 200
        assert "Cycling Guide" in response.text
        assert "fixture-only-private-value" not in response.text and "renamed" not in response.text


def test_public_work_limit_denies_before_search_and_refills(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    instant = [0.0]
    make = public_admission.make_work_limiter
    monkeypatch.setattr(public_admission, "make_work_limiter", lambda: make(lambda: instant[0]))
    area = tmp_path / "published"
    area.mkdir()
    (area / "guide.md").write_text("# Guide\n\n## Cycling\nA safe route.", encoding="utf-8")
    monkeypatch.setenv("REALM_PUBLIC_AREAS", "published")
    searches: list[int] = []
    original = app.hybrid_search

    def search(*args, **kwargs):
        searches.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(app, "hybrid_search", search)
    client = TestClient(app.build_public_app(data_dir=tmp_path))
    for _ in range(12):
        assert client.get("/api/public/search?q=cycling").status_code == 200
    denied = client.get("/api/public/search?q=cycling")
    assert denied.status_code == 429 and denied.headers["Retry-After"] == "1"
    assert len(searches) == 12
    instant[0] += 1
    assert client.get("/api/public/search?q=cycling").status_code == 200
