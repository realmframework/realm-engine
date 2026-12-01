"""Regression checks for scoped Brain metadata and conversational greetings."""

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core import agent_personas, local_ai_paths
from core.contracts import KnowledgeChunk, SearchResult, TutorResponse, WorkspaceConfig
from core.local_ai_contracts import LocalAiState
from features.ui import chat_store, query_routes, workspace


@pytest.mark.parametrize("suffix", ["/turn", "/turn/stream"])
def test_bare_greeting_ignores_workspace_context_and_default_dossier(
    suffix: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "knowledge_base").mkdir()
    monkeypatch.setattr(workspace, "REPO_ROOT", tmp_path)
    calls: list[str] = []
    chunk = KnowledgeChunk(id="note-1", title="Unrelated brief", file_path="note.md", content="Project plans", tags=[])
    results = [SearchResult(chunk=chunk, score=1)]

    def route(query: str, **_kw: object) -> dict[str, object]:
        calls.append("retrieval")
        return {"label": "Lookup", "intent": "lookup", "routed_query": query, "top_k": 5, "retrieval_mode": "lexical", "rrf_k": 60}

    def tutor(*_args: object, **_kw: object) -> TutorResponse:
        calls.append("model")
        return TutorResponse(answer="Normal answer", cited_titles=[], knowledge_gap_detected=False, recommended_topics=[])

    async def stream(*_args: object, **_kw: object) -> AsyncIterator[str]:
        calls.append("model")
        yield "Normal answer"

    agent_personas.save_agent(
        tmp_path, agent_id="lisbeth", name="Lisbeth", role="Forensic Analyst", default_format="lisbeth_dossier",
    )
    monkeypatch.setattr(local_ai_paths, "load_local_ai_state", lambda _root=None: LocalAiState())
    monkeypatch.setattr(local_ai_paths, "list_installed_builtin_models", lambda _root=None: ["compact-qwen35-4b"])
    app = FastAPI()
    app.include_router(query_routes.build_router(
        lambda: WorkspaceConfig(active_agent="lisbeth", language="de"),
        lambda: [chunk], route, lambda *_a, **_kw: results, lambda *_a, **_kw: [], tutor, stream,
    ))
    client = TestClient(app)
    path = "/api/chats/hello" + suffix
    assert client.post(path, json={"query": "Hi!", "agent_id": "lisbeth"}).status_code == 200
    saved = chat_store.get_chat_session("hello", chat_store.area_chat_path("knowledge_base"))
    assert saved is not None
    turn = saved.turns[-1]
    assert turn.agent_id == "lisbeth" and turn.format_name == "" and not turn.results
    assert turn.tutor is not None and turn.tutor.answer == "Hallo! Wie kann ich dir helfen?"
    assert calls == []

    prompt = "which model are you using"
    picker = {"provider": "builtin", "model": "ultra-qwen35-2b", "agent_id": "lisbeth"}
    expected = "Dieser Chat verwendet Qwen3.5 4B (Built-in Private AI)."
    assert client.post(path, json={**picker, "query": prompt}).status_code == 200
    saved = chat_store.get_chat_session("hello", chat_store.area_chat_path("knowledge_base"))
    assert saved is not None
    turn = saved.turns[-1]
    assert turn.format_name == "" and not turn.results and turn.telemetry == {"mode": "model_identity"}
    assert turn.tutor is not None and turn.tutor.answer == expected
    assert calls == []

    assert client.post(path, json={"query": "Hi! Explain the brief."}).status_code == 200
    assert calls == ["retrieval", "model"]
    calls.clear()
    assert client.post(path, json={"query": "Hi!", "format_id": "lisbeth_dossier"}).status_code == 200
    assert calls == ["retrieval", "model"]


def test_brain_metadata_uses_indexed_headings_and_resolves_only_vault_links(area_client: TestClient) -> None:
    documents = {
        "topic.md": "# Topic\n\n## Summary\nDetails.\n\n### Concept\nSee [[Reference#Details|details]] and [[Missing]].\n\n```\n### Faux\n[[Topic]]\n```",
        "reference.md": "# Reference\n\n## Details\nMore context.",
    }
    for filename, content in documents.items():
        assert area_client.post("/api/upload", json={"filename": filename, "content": content}).status_code == 200

    graph = area_client.get("/api/graph?all_areas=false&brain=true").json()
    notes = {n["label"]: n for n in graph["nodes"] if n["type"] == "doc"}
    assert notes["Topic"]["wiki_targets"] == [notes["Reference"]["id"]]
    assert [heading["label"] for heading in notes["Topic"]["concepts"]] == ["Summary", "Concept"]
    assert all("concepts" not in node for node in area_client.get("/api/graph").json()["nodes"])
