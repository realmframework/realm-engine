"""SSRF-guarded live URL, robots.txt AI-crawler & llms.txt fetcher for SEO/AEO/GEO Studio."""

from __future__ import annotations

import socket
from urllib.parse import urljoin, urlparse

import httpx

from core.net_security import resolve_pinned_url
from core.seo_contracts import AiBotRule
from core.version import APP_VERSION

MAX_FETCH_BYTES = 2 * 1024 * 1024
_PORTS = frozenset({80, 443, 8080, 8443})
AI_CRAWLERS: tuple[tuple[str, str, str], ...] = (
    ("OAI-SearchBot", "ChatGPT Search", "search"),
    ("PerplexityBot", "Perplexity", "search"),
    ("GPTBot", "OpenAI Training", "training"),
    ("ClaudeBot", "Anthropic Claude", "training"),
    ("Google-Extended", "Google Gemini", "training"),
    ("CCBot", "Common Crawl", "training"),
)


def _safe_get_text(raw_url: str, timeout: float = 10.0, max_bytes: int = MAX_FETCH_BYTES) -> tuple[str, int, str]:
    headers = {"User-Agent": f"REALM-Engine/{APP_VERSION} (+local-seo-auditor)", "Accept": "text/html,text/plain;q=0.9", "Connection": "close"}
    current = raw_url
    for _ in range(4):
        current, pinned_url, host_hdr, sni_host = resolve_pinned_url(current, allow_private=False, allowed_ports=_PORTS, resolve_dns=True, resolver=socket.getaddrinfo)
        with httpx.Client(timeout=timeout, follow_redirects=False, trust_env=False, headers=headers) as client:
            req = client.build_request("GET", pinned_url, headers={"Host": host_hdr}, extensions={"sni_hostname": sni_host})
            res = client.send(req, stream=True)
            try:
                if res.is_redirect and res.headers.get("location"):
                    current = urljoin(current, res.headers["location"])
                    continue
                buf = bytearray()
                for chunk in res.iter_bytes():
                    buf.extend(chunk)
                    if len(buf) > max_bytes:
                        break
                return current, res.status_code, bytes(buf).decode("utf-8", errors="replace")
            finally:
                res.close()
    raise ValueError("Too many redirects while fetching URL")


def parse_ai_crawler_rules(robots_txt: str | None) -> list[AiBotRule]:
    """Evaluate robots.txt Allow/Disallow rules for major AI search & training crawlers."""
    if robots_txt is None:
        return []
    groups: dict[str, list[tuple[str, str]]] = {}
    current_agents: list[str] = []
    for raw_line in robots_txt.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = (p.strip() for p in line.split(":", 1))
        kl = key.lower()
        if kl == "user-agent":
            if current_agents and groups.get(current_agents[-1]):
                current_agents = []
            agent = val.lower()
            current_agents.append(agent)
            groups.setdefault(agent, [])
        elif kl in {"allow", "disallow"} and current_agents:
            for agent in current_agents:
                groups.setdefault(agent, []).append((kl, val))

    rules: list[AiBotRule] = []
    for bot, engine, role in AI_CRAWLERS:
        directives = groups.get(bot.lower()) or groups.get("*") or []
        blocked = False
        for kind, path in directives:
            if kind == "disallow" and path in {"/", "/*"}:
                blocked = True
            elif kind == "allow" and path in {"/", "/*"}:
                blocked = False
        rules.append(AiBotRule(bot=bot, engine=engine, role="search" if role == "search" else "training", allowed=not blocked))
    return rules


def fetch_live_page_and_ai_signals(raw_url: str, timeout: float = 10.0) -> dict[str, object]:
    """Safely fetch live public HTML plus origin /robots.txt and /llms.txt signals."""
    final_url, status, html_body = _safe_get_text(raw_url, timeout=timeout)
    if status >= 400:
        raise ValueError(f"Live page returned HTTP {status}")
    parsed = urlparse(final_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    robots_txt: str | None = None
    has_llms_txt: bool | None = None
    try:
        _, r_st, r_body = _safe_get_text(f"{origin}/robots.txt", timeout=5.0, max_bytes=256 * 1024)
        robots_txt = r_body if r_st == 200 else ""
    except Exception:
        robots_txt = None
    try:
        _, l_st, l_body = _safe_get_text(f"{origin}/llms.txt", timeout=5.0, max_bytes=256 * 1024)
        has_llms_txt = l_st == 200 and len(l_body.strip()) >= 20
    except Exception:
        has_llms_txt = False
    return {"final_url": final_url, "raw_html": html_body, "robots_txt": robots_txt, "has_llms_txt": has_llms_txt}
