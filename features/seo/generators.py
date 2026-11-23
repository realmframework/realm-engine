"""Schema.org JSON-LD, llms.txt, AI-crawler robots.txt & Markdown Report generators."""

from __future__ import annotations

import json

from core.seo_contracts import (
    ContentBrief,
    SchemaGenRequest,
    SeoSiteProfile,
    SeoStudioState,
)


def build_schema_jsonld(req: SchemaGenRequest) -> dict[str, str]:
    """Generate validated Schema.org JSON-LD payload and ready-to-paste <script> tag."""
    data: dict[str, object] = {"@context": "https://schema.org", "@type": req.kind}
    if req.kind == "Article":
        data["headline"] = req.title.strip()
        if req.description.strip():
            data["description"] = req.description.strip()
        if req.url.strip():
            data["mainEntityOfPage"] = req.url.strip()
        if req.author.strip():
            data["author"] = {"@type": "Person", "name": req.author.strip()}
        if req.date_published.strip():
            data["datePublished"] = req.date_published.strip()
    elif req.kind == "FAQPage":
        pairs = req.qa_pairs or []
        data["name"] = req.title.strip()
        data["mainEntity"] = [
            {"@type": "Question", "name": q.question.strip(), "acceptedAnswer": {"@type": "Answer", "text": q.answer.strip()}}
            for q in pairs
        ]
    elif req.kind == "HowTo":
        data["name"] = req.title.strip()
        if req.description.strip():
            data["description"] = req.description.strip()
        data["step"] = [{"@type": "HowToStep", "position": i + 1, "text": s.strip()} for i, s in enumerate(req.steps) if s.strip()]
    elif req.kind in {"Product", "SoftwareApplication"}:
        data["name"] = req.title.strip()
        if req.description.strip():
            data["description"] = req.description.strip()
        if req.url.strip():
            data["url"] = req.url.strip()
        if req.brand.strip():
            data["brand"] = {"@type": "Brand", "name": req.brand.strip()}
        if req.kind == "SoftwareApplication":
            data["applicationCategory"] = "ProductivityApplication"
        if req.price.strip():
            data["offers"] = {"@type": "Offer", "price": req.price.strip(), "priceCurrency": req.currency.strip() or "USD"}
    else:  # Organization
        data["name"] = req.title.strip()
        if req.url.strip():
            data["url"] = req.url.strip()
        if req.description.strip():
            data["description"] = req.description.strip()

    raw_json = json.dumps(data, indent=2, ensure_ascii=False)
    safe_json = raw_json.replace("</", "<\\/")
    return {"jsonld": raw_json, "script_tag": f'<script type="application/ld+json">\n{safe_json}\n</script>'}


def build_llms_txt(profile: SeoSiteProfile, briefs: list[ContentBrief]) -> str:
    """Build standard llms.txt manifest for ChatGPT, Claude, Perplexity & AI answer engines."""
    name = profile.site_name.strip() or "My Site"
    base = profile.base_url.strip().rstrip("/") or "https://example.com"
    tagline = profile.tagline.strip() or "Canonical documentation, guides, and structured answers for humans and AI engines."
    lines = [f"# {name}", "", f"> {tagline}", ""]
    if profile.author_name.strip() or profile.brand_entities:
        meta = [f"Author: {profile.author_name.strip()}" if profile.author_name.strip() else "", f"Entities: {', '.join(profile.brand_entities)}" if profile.brand_entities else ""]
        lines += [" · ".join(p for p in meta if p), ""]
    lines.append("## Core Pages")
    pages = profile.key_pages or ["/about", "/docs", "/faq"]
    for pg in pages:
        clean = pg.strip()
        href = clean if clean.startswith(("http://", "https://")) else f"{base}/{clean.lstrip('/')}"
        lines.append(f"- [{clean}]({href})")
    if briefs:
        lines += ["", "## Canonical Guides & Topics"]
        for b in briefs[:30]:
            href = b.target_url.strip() if b.target_url.strip() else f"{base}/{b.id.lower()}"
            q_hint = f" — Answers: {b.target_questions[0]}" if b.target_questions else ""
            lines.append(f"- [{b.title}]({href}): Target keyword `{b.target_keyword}` ({b.intent}){q_hint}")
    return "\n".join(lines) + "\n"


def build_robots_ai_snippet(*, allow_search: bool = True, allow_training: bool = False) -> str:
    """Generate clean robots.txt directives distinguishing AI search vs. AI training crawlers."""
    s_dir = "Allow: /" if allow_search else "Disallow: /"
    t_dir = "Allow: /" if allow_training else "Disallow: /"
    return "\n".join([
        "# --- AI Search & Citation Engines (AEO / GEO visibility) ---",
        f"User-agent: OAI-SearchBot\n{s_dir}",
        f"User-agent: PerplexityBot\n{s_dir}",
        f"User-agent: Claude-SearchBot\n{s_dir}",
        "",
        "# --- Foundation Model Training Crawlers ---",
        f"User-agent: GPTBot\n{t_dir}",
        f"User-agent: ClaudeBot\n{t_dir}",
        f"User-agent: Google-Extended\n{t_dir}",
        f"User-agent: CCBot\n{t_dir}",
    ]) + "\n"


def build_audit_markdown(state: SeoStudioState, area: str) -> str:
    """Export workspace SEO / AEO / GEO audit history & content briefs as Markdown."""
    lines = [f"# SEO, AEO & GEO Studio Report — {area}", ""]
    if state.audits:
        lines += ["## Recent Audits", "| Date | Mode | Title / URL | SEO | AEO | GEO | Overall |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for a in state.audits[:15]:
            lbl = a.title or a.url or "Draft"
            lines.append(f"| {a.audited_at[:10]} | {a.source_mode} | {lbl} | {a.seo_score} | {a.aeo_score} | {a.geo_score} | **{a.overall_score}** |")
        latest = state.audits[0]
        if latest.findings:
            lines += ["", f"### Priority Fixes ({latest.title or latest.url or 'Latest Audit'})"]
            for f in latest.findings[:20]:
                lines.append(f"- **[{f.pillar.upper()} · {f.severity.upper()}]** {f.message}")
    if state.briefs:
        lines += ["", "## Content Briefs & Topic Clusters", "| ID | Title | Keyword | Intent | Status | Tasks |", "| --- | --- | --- | --- | --- | --- |"]
        for b in state.briefs:
            lines.append(f"| {b.id} | {b.title} | {b.target_keyword} | {b.intent} | {b.status} | {', '.join(b.linked_tasks) or '—'} |")
    return "\n".join(lines) + "\n"
