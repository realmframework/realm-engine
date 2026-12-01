"""Check that prepared lexical terms match the current local index."""

import pytest

from core.contracts import KnowledgeChunk, SearchQuery
from features.search import service


def test_local_search_reuses_terms_and_rebuilds_on_invalidation(monkeypatch: pytest.MonkeyPatch) -> None:
    snapshot = [KnowledgeChunk(id="a", title="Notes", file_path="notes.md", content="original subject", tags=[])]
    prepared = service.prepare_terms
    generations: list[list[KnowledgeChunk]] = []

    def record(chunks: list[KnowledgeChunk]) -> service.TermCounts:
        generations.append(chunks)
        return prepared(chunks)

    monkeypatch.setattr(service, "prepare_terms", record)
    search, clear = service.prepare_local_search(lambda: snapshot)
    query = SearchQuery(query="original")
    assert search(query, snapshot) == service.hybrid_search(query, snapshot)
    assert search(query, snapshot) and len(generations) == 1

    snapshot = [snapshot[0].model_copy(update={"content": "updated subject"})]
    assert search(query, snapshot) == [] and len(generations) == 2
    clear()
    assert search(SearchQuery(query="updated"), snapshot) and len(generations) == 3
