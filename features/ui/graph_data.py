"""Graph hierarchy derived from indexed guides, including small-vault section detail."""

import re
from collections import defaultdict
from pathlib import Path, PurePosixPath

from core.contracts import KnowledgeArea, KnowledgeChunk
from core.scope import resolve_chunk_url


def area_graph(
    area: KnowledgeArea,
    chunks: list[KnowledgeChunk],
    url_template: str = "",
    *,
    brain: bool = False,
) -> tuple[list[dict[str, object]], list[dict[str, str]]]:
    guides: dict[str, list[KnowledgeChunk]] = {}
    for chunk in chunks:
        guides.setdefault(chunk.doc_id or Path(chunk.file_path).stem, []).append(chunk)
    area_id = f"{area.name}:area"
    common = {"area": area.name, "area_color": area.color}
    nodes: list[dict[str, object]] = [{**common, "id": area_id, "label": area.display_name or area.name, "type": "area"}]
    links: list[dict[str, str]] = []
    aliases: dict[str, set[str]] = defaultdict(set)
    if brain:
        for doc_id, sections in guides.items():
            title = sections[0].title.split(" — ", 1)[0]
            for alias in (doc_id, PurePosixPath(doc_id).name, title):
                aliases[alias.casefold()].add(doc_id)
    tags = sorted({tag for sections in guides.values() for tag in sections[0].tags})
    for tag in tags:
        topic_id = f"{area.name}:topic:{tag}"
        nodes.append({**common, "id": topic_id, "label": tag, "type": "hub"})
        links.append({"source": area_id, "target": topic_id})
    for doc_id, sections in guides.items():
        chunk = sections[0]
        tagged = chunk.model_copy(update={"area": chunk.area or area.name, "doc_id": chunk.doc_id or doc_id})
        node_id = f"{area.name}:doc:{doc_id}"
        doc_url = resolve_chunk_url(tagged.model_copy(update={"title": tagged.title.split(" — ", 1)[0], "url": tagged.url.split("#", 1)[0]}), url_template)
        doc_node: dict[str, object] = {**common, "id": node_id, "doc_id": doc_id, "label": chunk.title.split(" — ", 1)[0], "type": "doc", "tags": chunk.tags}
        if doc_url:
            doc_node["url"] = doc_url
        if brain:
            doc_node["wiki_targets"] = _wiki_targets(area.name, doc_id, sections, aliases)
            if len(guides) < 18:
                doc_node["concepts"] = _indexed_concepts(sections)
        nodes.append(doc_node)
        links.extend({"source": f"{area.name}:topic:{tag}", "target": node_id} for tag in chunk.tags)
        if not chunk.tags:
            links.append({"source": area_id, "target": node_id})
        if len(guides) <= 5:
            for index, section in enumerate(sections):
                section_id = f"{node_id}:section:{index}"
                label = section.title.split(" — ", 1)[-1]
                sec_tagged = section.model_copy(update={"area": section.area or area.name, "doc_id": section.doc_id or doc_id})
                sec_url = resolve_chunk_url(sec_tagged, url_template)
                sec_node: dict[str, object] = {**common, "id": section_id, "doc_id": doc_id, "section_index": index, "label": label, "type": "section"}
                if sec_url:
                    sec_node["url"] = sec_url
                nodes.append(sec_node)
                links.append({"source": node_id, "target": section_id})
    return nodes, links


_WIKI_LINK = re.compile(r"\[\[([^\[\]\n|#]{1,320})(?:[#|][^\]\n]{0,320})?\]\]")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_SUBHEADING = re.compile(r"(?m)^ {0,3}### (.+?)\s*$")


def _prose(text: str) -> str:
    lines: list[str] = []
    fence = ""
    for line in text.splitlines():
        match = _FENCE.match(line)
        if match and not fence:
            fence = match[1]
        elif fence:
            if match and match[1].startswith(fence) and not line[match.end():].strip():
                fence = ""
        else:
            lines.append(line)
    return "\n".join(lines)


def _wiki_targets(
    area: str, doc_id: str, chunks: list[KnowledgeChunk], aliases: dict[str, set[str]],
) -> list[str]:
    targets: set[str] = set()
    for section in chunks:
        for match in _WIKI_LINK.finditer(_prose(section.content)):
            name = match[1].strip().casefold().removesuffix(".md")
            relative = f"{PurePosixPath(doc_id).parent.as_posix()}/{name}".removeprefix("./").casefold()
            resolved = aliases.get(relative) or aliases.get(name, set())
            if len(resolved) == 1 and doc_id not in resolved:
                targets.add(f"{area}:doc:{next(iter(resolved))}")
            if len(targets) >= 48:
                return sorted(targets)
    return sorted(targets)


def _indexed_concepts(chunks: list[KnowledgeChunk]) -> list[dict[str, str | int]]:
    concepts: list[dict[str, str | int]] = []
    for index, section in enumerate(chunks):
        _, _, label = section.title.partition(" — ")
        headings = [label] if label and label != "Overview" else []
        headings.extend(_SUBHEADING.findall(_prose(section.content)))
        for heading in headings[: 5 - len(concepts)]:
            concepts.append({"label": heading[:180], "section_index": index})
        if len(concepts) == 5:
            break
    return concepts
