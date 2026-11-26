"""BM25 term preparation and ranking over the currently scoped candidates."""

import math
import re
from collections import Counter

from core.contracts import KnowledgeChunk, SearchResult

_TOKEN_RE = re.compile(r"\w+")
_STOPWORDS = frozenset([
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "could", "did", "do", "does", "for", "from", "had", "has", "have", "how", "i", "in", "is", "it", "its", "me", "my",
    "of", "on", "or", "our", "should", "that", "the", "their", "them", "there", "these", "they", "this", "to", "was", "we", "were", "what", "when", "where", "which", "who", "why", "will", "with", "would", "you", "your",
    "aber", "als", "am", "auch", "auf", "aus", "bei", "bin", "bis", "das", "dem", "den", "der", "des", "die", "ein", "eine", "einem", "einen", "einer", "es", "fuer", "für", "hat", "ich", "im", "ist", "mit", "nach", "nicht", "oder", "sich", "sie", "sind", "und", "uns", "vom", "von", "war", "wie", "wir", "zu", "zum", "zur",
    "al", "como", "con", "de", "del", "el", "en", "la", "las", "lo", "los", "para", "por", "que", "se", "su", "un", "una", "y",
])
_BM25_K1, _BM25_B = 1.5, 0.75


def tokenize(text: str) -> list[str]:
    """Extract lowercase word tokens while stripping punctuation and preserving identifiers."""
    return _TOKEN_RE.findall(text.casefold())


def query_terms(query: str) -> list[str]:
    """Extract deduplicated query terms, filtering stopwords when meaningful terms exist."""
    raw = list(dict.fromkeys(tokenize(query)))
    filtered = [term for term in raw if term not in _STOPWORDS]
    return filtered or raw


def _weighted_term_counts(chunk: KnowledgeChunk) -> tuple[dict[str, float], float]:
    counts: dict[str, float] = {}
    title_toks = tokenize(chunk.title)
    tag_toks = tokenize(" ".join(chunk.tags))
    body_toks = tokenize(chunk.content)
    for token, freq in Counter(title_toks).items():
        counts[token] = counts.get(token, 0.0) + freq * 3.0
    for token, freq in Counter(tag_toks).items():
        counts[token] = counts.get(token, 0.0) + freq * 2.0
    for token, freq in Counter(body_toks).items():
        counts[token] = counts.get(token, 0.0) + float(freq)
    doc_len = float(len(title_toks) * 3 + len(tag_toks) * 2 + len(body_toks)) or 1.0
    return counts, doc_len


def keyword_score(query: str, chunk: KnowledgeChunk) -> float:
    """Compute a punctuation-safe, field-weighted saturated lexical score for one chunk."""
    terms = query_terms(query)
    if not terms:
        return 0.0
    counts, _ = _weighted_term_counts(chunk)
    score = 0.0
    for term in terms:
        tf = counts.get(term, 0.0)
        if tf > 0.0:
            score += (tf * (_BM25_K1 + 1.0)) / (tf + _BM25_K1)
    return score


TermCounts = dict[int, tuple[dict[str, float], float]]


def prepare_terms(chunks: list[KnowledgeChunk]) -> TermCounts:
    return {id(chunk): _weighted_term_counts(chunk) for chunk in chunks}


def bm25_scores(query: str, chunks: list[KnowledgeChunk], prepared: TermCounts | None = None) -> dict[str, float]:
    terms = query_terms(query)
    if not terms or not chunks:
        return {c.id: 0.0 for c in chunks}
    parsed = [(c.id, *prepared[id(c)]) for c in chunks] if prepared is not None else [(c.id, *_weighted_term_counts(c)) for c in chunks]
    avgdl = sum(dl for _, _, dl in parsed) / len(parsed)
    n_docs = len(parsed)
    df = {term: sum(1 for _, counts, _ in parsed if term in counts) for term in terms}
    idfs = {term: 1.0 + math.log((n_docs - freq + 0.5) / (freq + 0.5) + 1.0) for term, freq in df.items() if freq > 0}
    scores: dict[str, float] = {}
    for cid, counts, dl in parsed:
        denom_scale = _BM25_K1 * (1.0 - _BM25_B + _BM25_B * (dl / avgdl))
        total = 0.0
        for term, idf in idfs.items():
            tf = counts.get(term, 0.0)
            if tf > 0.0:
                total += idf * ((tf * (_BM25_K1 + 1.0)) / (tf + denom_scale))
        scores[cid] = total
    return scores


def lexical_rank(query: str, chunks: list[KnowledgeChunk], top_k: int, prepared: TermCounts | None = None) -> list[SearchResult]:
    scores = bm25_scores(query, chunks, prepared)
    scored = [SearchResult(chunk=c, score=scores[c.id]) for c in chunks if scores[c.id] > 0.0]
    scored.sort(key=lambda result: (-result.score, result.chunk.id))
    return scored[:top_k]
