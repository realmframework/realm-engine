"""Bound public tutor evidence and the estimate for a possible vector rerank."""

from html import escape

from core.contracts import KnowledgeChunk, SearchResult


def scoped_evidence(chunk: KnowledgeChunk) -> KnowledgeChunk:
    return chunk.model_copy(update={"title": chunk.title[:300], "url": chunk.url[:800], "content": chunk.content[:3800]})


def evidence_bytes(chunks: list[KnowledgeChunk]) -> int:
    return sum(len(escape(c.title + c.url + c.content, quote=False).encode("utf-8")) + 60 for c in chunks)


def bounded_results(results: list[SearchResult]) -> list[SearchResult]:
    return [result.model_copy(update={"chunk": scoped_evidence(result.chunk)}) for result in results]
