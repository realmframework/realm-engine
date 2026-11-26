"""Catalog serialization for the public metadata endpoint."""

from collections.abc import Callable

from core import contracts
from core.scope import resolve_chunk_url
from features.ui.starter_prompts import build_starter_prompts
from features.ui.workspace import group_chunks_into_guides


def build_public_catalog(
    published_areas: list[contracts.KnowledgeArea], scoped: list[contracts.KnowledgeChunk],
    url_template: str, safe_public_url: Callable[[str], str],
) -> dict[str, object]:
    guides, by_doc, tag_counts, catalog = group_chunks_into_guides(scoped), {(c.area, c.doc_id): c for c in scoped}, {}, []
    for guide in guides:
        raw_tags = guide.get("tags")
        tags = [str(t) for t in raw_tags] if isinstance(raw_tags, list) else []
        for tag in dict.fromkeys(tags):
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
        first = by_doc.get((str(guide.get("area", "")), str(guide.get("doc_id", ""))))
        doc_url = safe_public_url(resolve_chunk_url(first.model_copy(update={"title": str(guide.get("title", "")), "url": first.url.split("#", 1)[0]}), url_template)) if first else ""
        raw_sections = guide.get("sections")
        catalog.append({"area": guide.get("area", ""), "doc_id": guide.get("doc_id", ""), "subfolder": guide.get("subfolder", ""), "title": guide.get("title", ""), "description": first.description if first else "", "tags": tags, "url": doc_url, "section_count": len(raw_sections) if isinstance(raw_sections, list) else 0})
    sorted_tags = [{"name": n, "count": c} for n, c in sorted(tag_counts.items(), key=lambda pair: (-pair[1], pair[0]))]
    return {"areas": [a.model_dump() for a in published_areas], "tags": sorted_tags, "starter_prompts": build_starter_prompts(scoped, [str(t["name"]) for t in sorted_tags]), "guides": catalog, "doc_count": len(catalog), "embeddings_active": any(bool(c.embedding) for c in scoped)}
