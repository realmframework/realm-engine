"""Pure-function HTML & Markdown signal extractors for SEO, AEO & GEO scoring."""

from __future__ import annotations

import html
import json
import re
from urllib.parse import urlparse

_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPT_STYLE_RE = re.compile(r"<(script|style|noscript)[^>]*>.*?</\1>", re.I | re.S)
_JSONLD_RE = re.compile(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.I | re.S)
_YEAR_RE = re.compile(r"\b202[4-9]\b")


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAG_RE.sub(" ", text))).strip()


def extract_html_signals(raw_html: str, url: str) -> dict[str, object]:
    title_m = re.search(r"<title[^>]*>(.*?)</title>", raw_html, re.I | re.S)
    title = _clean(title_m.group(1)) if title_m else ""
    meta_desc = ""
    for m in re.finditer(r"<meta\b([^>]+)>", raw_html, re.I):
        attrs = m.group(1)
        if re.search(r'name=["\']description["\']', attrs, re.I):
            cm = re.search(r'content=["\']([^"\']*)["\']', attrs, re.I)
            if cm:
                meta_desc = html.unescape(cm.group(1)).strip()
    has_canonical = bool(re.search(r'<link[^>]+rel=["\']canonical["\']', raw_html, re.I))
    has_og = bool(re.search(r'property=["\']og:title["\']', raw_html, re.I))
    has_date = bool(re.search(r"<time\b|datePublished|dateModified|article:published_time", raw_html, re.I))
    schema_types: list[str] = []
    for raw_ld in _JSONLD_RE.findall(raw_html):
        try:
            parsed = json.loads(raw_ld.strip())
            nodes = parsed if isinstance(parsed, list) else (parsed.get("@graph", [parsed]) if isinstance(parsed, dict) else [])
            for node in nodes:
                if isinstance(node, dict) and isinstance(node.get("@type"), str):
                    schema_types.append(node["@type"])
        except Exception:
            continue
    clean_html = _SCRIPT_STYLE_RE.sub(" ", raw_html)
    h1s = [_clean(x) for x in re.findall(r"<h1[^>]*>(.*?)</h1>", clean_html, re.I | re.S) if _clean(x)]
    h2s = [_clean(x) for x in re.findall(r"<h2[^>]*>(.*?)</h2>", clean_html, re.I | re.S) if _clean(x)]
    h3s = [_clean(x) for x in re.findall(r"<h3[^>]*>(.*?)</h3>", clean_html, re.I | re.S) if _clean(x)]
    paras = [_clean(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", clean_html, re.I | re.S) if _clean(x)]
    lists = len(re.findall(r"<(?:ul|ol)\b", clean_html, re.I))
    tables = len(re.findall(r"<table\b", clean_html, re.I))
    imgs = re.findall(r"<img\b([^>]*)>", clean_html, re.I)
    missing_alt = sum(1 for a in imgs if not re.search(r'\balt=["\'][^"\']+["\']', a, re.I))
    host = urlparse(url).netloc.lower()
    ext_links = sum(1 for h in re.findall(r'<a[^>]+href=["\'](https?://[^"\']+)["\']', clean_html, re.I) if not host or urlparse(h).netloc.lower() != host)
    body = _clean(clean_html)
    return {
        "title": title or (h1s[0] if h1s else ""), "meta_desc": meta_desc, "has_canonical": has_canonical,
        "has_og": has_og, "has_date": has_date or bool(_YEAR_RE.search(body)), "schema_types": sorted(set(schema_types)),
        "h1s": h1s, "h2s": h2s, "h3s": h3s, "paras": paras, "lists": lists, "tables": tables,
        "img_count": len(imgs), "missing_alt": missing_alt, "ext_links": ext_links, "body": body, "is_html": True,
    }


def extract_markdown_signals(md: str) -> dict[str, object]:
    title, meta_desc, has_date = "", "", bool(_YEAR_RE.search(md))
    body_md = md
    fm = re.match(r"^---\s*\n(.*?)\n---\s*\n", md, re.S)
    if fm:
        body_md = md[fm.end():]
        for line in fm.group(1).splitlines():
            if line.lower().startswith("title:"):
                title = line.split(":", 1)[1].strip().strip('"\'')
            elif line.lower().startswith("description:"):
                meta_desc = line.split(":", 1)[1].strip().strip('"\'')
    h1s = [m.strip() for m in re.findall(r"^#\s+(.+)$", body_md, re.M)]
    h2s = [m.strip() for m in re.findall(r"^##\s+(.+)$", body_md, re.M)]
    h3s = [m.strip() for m in re.findall(r"^###\s+(.+)$", body_md, re.M)]
    paras = [b.strip() for b in re.split(r"\n\s*\n", body_md) if b.strip() and not b.lstrip().startswith(("#", "-", "*", ">", "|", "```"))]
    lists = len(re.findall(r"(?:^|\n)(?:[-*]|\d+\.)\s+", body_md))
    tables = len(re.findall(r"\n\|[-:\s|]+\|\n", body_md))
    ext_links = len(re.findall(r"\[[^\]]+\]\(https?://[^)]+\)", body_md))
    imgs = re.findall(r"!\[([^\]]*)\]\([^)]+\)", body_md)
    missing_alt = sum(1 for alt in imgs if not alt.strip())
    body = re.sub(r"\s+", " ", re.sub(r"[#*_`>\[\]()]+", " ", body_md)).strip()
    return {
        "title": title or (h1s[0] if h1s else ""), "meta_desc": meta_desc, "has_canonical": False, "has_og": False,
        "has_date": has_date, "schema_types": [], "h1s": h1s, "h2s": h2s, "h3s": h3s, "paras": paras,
        "lists": lists, "tables": tables, "img_count": len(imgs), "missing_alt": missing_alt,
        "ext_links": ext_links, "body": body, "is_html": False,
    }
