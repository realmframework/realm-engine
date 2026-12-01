"""Hybrid BM25 + dense cosine + RRF search service."""

import math
import threading
from collections.abc import Callable

from core.contracts import KnowledgeChunk, SearchQuery, SearchResult
from core.scope import matches_scope
from features.search.lexical import TermCounts, bm25_scores, lexical_rank, prepare_terms


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute finite cosine similarity; return 0.0 for mismatched, zero, or non-finite vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot_product = sum(a * b for a, b in zip(vec_a, vec_b, strict=True))
    magnitude_a = math.sqrt(sum(a * a for a in vec_a))
    magnitude_b = math.sqrt(sum(b * b for b in vec_b))
    if not (math.isfinite(dot_product) and math.isfinite(magnitude_a) and math.isfinite(magnitude_b)) or magnitude_a == 0.0 or magnitude_b == 0.0:
        return 0.0
    sim = dot_product / (magnitude_a * magnitude_b)
    return sim if math.isfinite(sim) else 0.0


def hybrid_search(search_query: SearchQuery, chunks: list[KnowledgeChunk], query_embedding: list[float] | None = None, *, prepared: TermCounts | None = None) -> list[SearchResult]:
    """Run BM25 lexical, dense cosine vector, or RRF hybrid search and return up to ``top_k``."""
    candidates = [
        chunk for chunk in chunks
        if matches_scope(chunk, search_query.doc_id, search_query.subfolder)
        and (not search_query.tag_filter or search_query.tag_filter.lower() in {tag.lower() for tag in chunk.tags})
    ]
    query = search_query.query.strip()
    if not query:
        if not search_query.tag_filter and search_query.doc_id is None and search_query.subfolder is None:
            return []
        return [SearchResult(chunk=chunk, score=1.0) for chunk in candidates[: search_query.top_k]]

    mode = search_query.retrieval_mode
    has_vectors = bool(query_embedding) and any(bool(chunk.embedding) for chunk in candidates)
    if mode == "lexical" or not has_vectors:
        return lexical_rank(query, candidates, search_query.top_k, prepared)

    q_vec = query_embedding or []
    if mode == "vector":
        vec_scored = [
            SearchResult(chunk=chunk, score=sim)
            for chunk in candidates
            if chunk.embedding and (sim := cosine_similarity(q_vec, chunk.embedding)) > 0.0
        ]
        vec_scored.sort(key=lambda result: (-result.score, result.chunk.id))
        return vec_scored[: search_query.top_k] or lexical_rank(query, candidates, search_query.top_k, prepared)

    lex_map = bm25_scores(query, candidates, prepared)
    vec_map = {c.id: cosine_similarity(q_vec, c.embedding) if c.embedding else 0.0 for c in candidates}
    active = [c for c in candidates if lex_map[c.id] > 0.0 or vec_map[c.id] > 0.0]
    if not active:
        return []
    lex_ranks = {c.id: idx + 1 for idx, c in enumerate(sorted((c for c in active if lex_map[c.id] > 0.0), key=lambda c: (-lex_map[c.id], c.id)))}
    vec_ranks = {c.id: idx + 1 for idx, c in enumerate(sorted((c for c in active if vec_map[c.id] > 0.0), key=lambda c: (-vec_map[c.id], c.id)))}

    fused: list[tuple[float, float, SearchResult]] = []
    for chunk in active:
        rrf = (1.0 / (search_query.rrf_k + lex_ranks[chunk.id]) if chunk.id in lex_ranks else 0.0) + (
            1.0 / (search_query.rrf_k + vec_ranks[chunk.id]) if chunk.id in vec_ranks else 0.0
        )
        total = lex_map[chunk.id] + vec_map[chunk.id] + rrf
        fused.append((rrf, total, SearchResult(chunk=chunk, score=total)))
    fused.sort(key=lambda item: (-item[0], -item[1], item[2].chunk.id))
    return [item[2] for item in fused[: search_query.top_k]]


def prepare_public_search(chunks: list[KnowledgeChunk], search: Callable[..., list[SearchResult]]) -> Callable[..., list[SearchResult]]:
    """Tokenize the immutable publication once and reuse it for every request."""
    prepared = prepare_terms(chunks)

    def search_snapshot(query: SearchQuery, scope: list[KnowledgeChunk], query_embedding: list[float] | None = None) -> list[SearchResult]:
        return search(query, scope, query_embedding=query_embedding, prepared=prepared)

    return search_snapshot


def prepare_local_search(index: Callable[[], list[KnowledgeChunk]]) -> tuple[Callable[..., list[SearchResult]], Callable[[], None]]:
    """Reuse term counts for one bounded local index generation."""
    lock = threading.Lock()
    current: list[KnowledgeChunk] | None = None
    terms: TermCounts | None = None

    def search(query: SearchQuery, chunks: list[KnowledgeChunk], query_embedding: list[float] | None = None) -> list[SearchResult]:
        nonlocal current, terms
        with lock:
            snapshot = index()
            if snapshot is not current:
                current, terms = snapshot, prepare_terms(snapshot) if len(snapshot) <= 10_000 else None
            prepared = terms
        return hybrid_search(query, chunks, query_embedding, prepared=prepared)

    def clear() -> None:
        nonlocal current, terms
        with lock:
            current, terms = None, None

    return search, clear
