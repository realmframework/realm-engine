"""Pure-function deterministic SEO, AEO (Answer Engine) & GEO (Generative Engine) scorer."""

from __future__ import annotations

import re

from core.seo_contracts import AiBotRule, SeoFinding, SeoPillar, SeoSeverity
from features.seo.extractors import extract_html_signals, extract_markdown_signals

_QUESTION_RE = re.compile(r"(?:\?$|^(?:what|how|why|when|where|which|who|can|does|is|are|should|was|wie|warum|qué|cómo|por qué)\b)", re.I)
_STAT_RE = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:%|ms|s|sec|seconds|mb|gb|kb|x|hours|days|years|usd|eur|\$|€)\b", re.I)
_DEF_RE = re.compile(r"\b(?:is a|is an|refers to|means|defined as|consists of|ist ein|es un)\b", re.I)
_SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _str_list(sig: dict[str, object], key: str) -> list[str]:
    val = sig.get(key)
    return [str(x) for x in val] if isinstance(val, list) else []


def _int_val(sig: dict[str, object], key: str) -> int:
    val = sig.get(key, 0)
    return val if isinstance(val, int) else 0


def analyze_content(*, raw_html: str = "", markdown_text: str = "", url: str = "", target_keyword: str = "", ai_crawlers: list[AiBotRule] | None = None, has_llms_txt: bool | None = None) -> dict[str, object]:
    sig = extract_html_signals(raw_html, url) if raw_html.strip() else extract_markdown_signals(markdown_text)
    title, meta_desc, body = str(sig["title"]), str(sig["meta_desc"]), str(sig["body"])
    h1s, h2s, h3s, paras, schema_types = _str_list(sig, "h1s"), _str_list(sig, "h2s"), _str_list(sig, "h3s"), _str_list(sig, "paras"), _str_list(sig, "schema_types")
    words = re.findall(r"\b[\w'-]+\b", body)
    wc, kw = len(words), target_keyword.strip().lower()
    findings: list[SeoFinding] = []
    scores: dict[SeoPillar, int] = {"seo": 100, "aeo": 100, "geo": 100}

    def _pen(pillar: SeoPillar, pts: int, sev: SeoSeverity, code: str, msg: str) -> None:
        scores[pillar] = max(0, scores[pillar] - pts)
        findings.append(SeoFinding(pillar=pillar, severity=sev, code=code, message=msg))

    # --- PILLAR 1: TECHNICAL & ON-PAGE SEO ---
    if not title:
        _pen("seo", 22, "high", "missing_title", "Add a clear page <title> or H1 headline (30–65 characters).")
    elif not (25 <= len(title) <= 68):
        _pen("seo", 10, "medium", "title_length", f"Title is {len(title)} chars — aim for 30–65 chars to avoid SERP truncation.")
    if not meta_desc:
        _pen("seo", 14, "medium", "missing_meta_desc", "Add a meta description (70–160 chars) summarizing the page value.")
    elif not (65 <= len(meta_desc) <= 165):
        _pen("seo", 6, "low", "meta_desc_length", f"Meta description is {len(meta_desc)} chars — optimal range is 70–160 chars.")
    if len(h1s) != 1:
        _pen("seo", 14, "high" if not h1s else "medium", "h1_count", f"Found {len(h1s)} H1 headings — use exactly 1 primary H1.")
    if not h2s:
        _pen("seo", 10, "medium", "missing_h2", "Add H2 subheadings to structure scannable topic sections.")
    if wc < 250:
        _pen("seo", 14, "medium", "thin_content", f"Content has {wc} words — target at least 300+ focused words for topical depth.")
    if _int_val(sig, "missing_alt") > 0:
        _pen("seo", 8, "low", "missing_img_alt", f"{sig['missing_alt']} image(s) lack descriptive alt text.")
    if sig["is_html"] and not sig["has_canonical"]:
        _pen("seo", 8, "low", "missing_canonical", "Add <link rel=\"canonical\"> to prevent duplicate-URL indexing.")
    if kw:
        first_150 = " ".join(words[:150]).lower()
        if kw not in title.lower() and not any(kw in h.lower() for h in h1s):
            _pen("seo", 14, "high", "kw_missing_head", f"Target keyword '{target_keyword}' is missing from Title and H1.")
        if kw not in first_150:
            _pen("seo", 8, "medium", "kw_missing_intro", f"Introduce target keyword '{target_keyword}' naturally in the opening 150 words.")

    # --- PILLAR 2: AEO (ANSWER ENGINE OPTIMIZATION) ---
    q_heads = [h for h in [*h2s, *h3s] if _QUESTION_RE.search(h)]
    direct_answers = [p for p in paras if 30 <= len(p.split()) <= 85]
    if not q_heads:
        _pen("aeo", 24, "high", "no_question_headings", "Add question-led H2/H3 headings (e.g. 'How does X work?') for direct answer extraction.")
    if not direct_answers:
        _pen("aeo", 20, "high", "no_direct_answer", "Include concise 40–75 word direct-answer paragraphs immediately under key headings.")
    if _int_val(sig, "lists") == 0 and _int_val(sig, "tables") == 0:
        _pen("aeo", 18, "medium", "no_structured_blocks", "Add bulleted lists, numbered steps, or a comparison table for featured snippets.")
    if not any(t in {"FAQPage", "HowTo", "QAPage"} for t in schema_types):
        _pen("aeo", 16, "medium", "no_aeo_schema", "Embed FAQPage or HowTo JSON-LD schema so answer engines parse Q&A cleanly.")
    if not _DEF_RE.search(" ".join(paras[:2])):
        _pen("aeo", 10, "low", "weak_opening_def", "Start with a crisp entity-first definition ('<Topic> is a ...') in the intro.")

    # --- PILLAR 3: GEO (GENERATIVE ENGINE OPTIMIZATION) ---
    stat_hits, ext_links = len(_STAT_RE.findall(body)), _int_val(sig, "ext_links")
    if stat_hits < 2:
        _pen("geo", 22, "high", "low_stat_density", "Add concrete numbers, benchmarks, or percentages — generative engines prefer verifiable facts.")
    if ext_links == 0:
        _pen("geo", 18, "medium", "no_external_citations", "Cite at least 1–2 primary authoritative sources to raise LLM citation trust.")
    if not schema_types:
        _pen("geo", 16, "medium", "no_jsonld", "Add Schema.org JSON-LD (Article/SoftwareApplication/Organization) to disambiguate entities.")
    if not sig["has_date"]:
        _pen("geo", 12, "low", "missing_freshness", "Include visible publish/update date metadata so AI engines trust content freshness.")
    if has_llms_txt is False:
        _pen("geo", 14, "medium", "missing_llms_txt", "Publish /llms.txt at site root to guide ChatGPT, Claude & Perplexity to canonical docs.")
    blocked_search = [r.bot for r in (ai_crawlers or []) if r.role == "search" and not r.allowed]
    if blocked_search:
        _pen("geo", 18, "high", "ai_search_blocked", f"robots.txt blocks AI search crawlers ({', '.join(blocked_search)}) — allow them to appear in AI answers.")

    findings.sort(key=lambda f: _SEVERITY_ORDER[f.severity])
    metrics: dict[str, int | float | str | bool] = {
        "title_chars": len(title), "meta_desc_chars": len(meta_desc), "h1_count": len(h1s), "h2_count": len(h2s),
        "question_headings": len(q_heads), "direct_answer_blocks": len(direct_answers),
        "lists_and_tables": _int_val(sig, "lists") + _int_val(sig, "tables"), "stat_signals": stat_hits,
        "external_citations": ext_links, "schema_count": len(schema_types),
        "schema_types": ", ".join(schema_types) if schema_types else "None",
    }
    return {
        "title": title[:200], "seo_score": scores["seo"], "aeo_score": scores["aeo"], "geo_score": scores["geo"],
        "overall_score": round((scores["seo"] + scores["aeo"] + scores["geo"]) / 3),
        "word_count": wc, "metrics": metrics, "findings": findings[:60],
    }
