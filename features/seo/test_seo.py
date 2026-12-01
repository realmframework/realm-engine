"""Tests for SEO, AEO & GEO Studio: scoring, Local-Only Lock, SSRF, JSON-LD, llms.txt & Work Board push."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.json_store import area_store_path
from features.seo import fetcher
from features.seo import router as seo_router


def _client(root: Path, *, area: str = "knowledge_base", local_only: bool = False) -> TestClient:
    app = FastAPI()
    app.include_router(seo_router.build_router(lambda: root, lambda: area, lambda: local_only))
    return TestClient(app)


def test_offline_seo_aeo_geo_scoring_and_browser_dom_seam(tmp_path: Path) -> None:
    client = _client(tmp_path)
    ov0 = client.get("/api/seo").json()
    assert ov0["audits"] == [] and ov0["briefs"] == []
    assert not area_store_path("knowledge_base", "seo_studio.json", tmp_path).exists()

    # 1. Weak thin draft scores poorly across SEO / AEO / GEO
    weak = client.post("/api/seo/analyze", json={"markdown_text": "Just a tiny note without headings.", "target_keyword": "hybrid rag"})
    assert weak.status_code == 200
    a_weak = weak.json()["audit"]
    assert a_weak["seo_score"] < 65 and a_weak["aeo_score"] < 50 and a_weak["geo_score"] < 60
    codes = {f["code"] for f in a_weak["findings"]}
    assert {"missing_title", "kw_missing_head", "no_question_headings", "low_stat_density"} <= codes

    # 2. Rich HTML passed via browser_dom plug-in seam scores >= 90 across all 3 pillars!
    filler = " ".join(["local hybrid retrieval architecture privacy benchmark citation verification"] * 38)
    rich_html = f"""<!doctype html><html><head>
    <title>Local Hybrid RAG Architecture Guide for Solopreneurs 2026</title>
    <meta name="description" content="Learn how local hybrid RAG delivers 45ms offline search with 100% GDPR privacy and verifiable citations."/>
    <link rel="canonical" href="https://example.com/local-hybrid-rag"/>
    <meta property="og:title" content="Local Hybrid RAG"/>
    <script type="application/ld+json">{{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[]}}</script>
    </head><body><article><time datetime="2026-11-01">2026</time>
    <h1>Local Hybrid RAG Architecture Guide</h1>
    <p>Local hybrid RAG is a retrieval pattern combining BM25 lexical search with dense vector embeddings in under 45ms on local hardware while reducing cloud API spend by 85% across everyday knowledge vaults.</p>
    <h2>How does local hybrid RAG protect sensitive documents?</h2>
    <p>Local hybrid RAG processes 100% of files directly on your device with zero external transmission. By fusing SQLite FTS5 keyword scoring with local embeddings, teams achieve sub-50ms precision and verifiable page-level citations without leaking private notes to third-party servers.</p>
    <ul><li>Zero cloud uploads</li><li>References <a href="https://gdpr.eu/">GDPR</a> and <a href="https://www.iso.org/standard/27001">ISO 27001</a></li></ul>
    <p>{filler}</p></article></body></html>"""
    strong = client.post("/api/seo/analyze", json={"url": "https://example.com/local-hybrid-rag", "raw_html": rich_html, "target_keyword": "local hybrid rag", "source_mode": "browser_dom"})
    assert strong.status_code == 200
    a_str = strong.json()["audit"]
    assert a_str["source_mode"] == "browser_dom"
    assert a_str["seo_score"] >= 95 and a_str["aeo_score"] >= 95 and a_str["geo_score"] >= 95
    assert client.delete(f"/api/seo/audits/{a_weak['id']}").status_code == 200
    assert client.delete("/api/seo/audits/missing").status_code == 404


def test_local_only_lock_ssrf_guard_and_ai_crawler_robots_parser(tmp_path: Path) -> None:
    locked = _client(tmp_path, local_only=True)
    res_lock = locked.post("/api/seo/analyze", json={"url": "https://example.com", "fetch_live": True})
    assert res_lock.status_code == 403

    # SSRF guard blocks loopback & link-local metadata even when local_only is False
    unlocked = _client(tmp_path, local_only=False)
    assert unlocked.post("/api/seo/analyze", json={"url": "http://127.0.0.1:8000/", "fetch_live": True}).status_code == 400
    assert unlocked.post("/api/seo/analyze", json={"url": "http://169.254.169.254/latest/meta-data/", "fetch_live": True}).status_code == 400

    # robots.txt parser distinguishes AI search vs. training crawlers
    robots = "User-agent: OAI-SearchBot\nAllow: /\nUser-agent: GPTBot\nDisallow: /\nUser-agent: PerplexityBot\nDisallow: /\n"
    rules = {r.bot: r.allowed for r in fetcher.parse_ai_crawler_rules(robots)}
    assert rules["OAI-SearchBot"] is True and rules["GPTBot"] is False and rules["PerplexityBot"] is False


def test_schema_jsonld_llms_txt_briefs_work_board_push_and_symlink_guard(tmp_path: Path) -> None:
    client = _client(tmp_path)

    # Schema JSON-LD escapes </script> safely & builds valid JSON
    sc = client.post("/api/seo/schema", json={
        "kind": "FAQPage", "title": "GEO FAQ </script>",
        "qa_pairs": [{"question": "What is GEO?", "answer": "Generative Engine Optimization."}],
    })
    assert sc.status_code == 200
    parsed = json.loads(sc.json()["jsonld"])
    assert parsed["@type"] == "FAQPage" and parsed["mainEntity"][0]["name"] == "What is GEO?"
    assert "</script>" not in sc.json()["script_tag"].split("\n", 1)[1].rsplit("\n", 1)[0]

    # Site profile + Content brief -> llms.txt & Work OS Board push
    assert client.put("/api/seo/profile", json={
        "site_name": "REALM Docs", "base_url": "https://realm.example",
        "tagline": "Local-first AI Knowledge OS.", "brand_entities": ["REALM Engine", "Hybrid RAG"],
        "key_pages": ["/docs", "/faq"],
    }).status_code == 200

    br = client.post("/api/seo/briefs", json={
        "title": "Hybrid RAG Privacy Guide", "target_keyword": "local hybrid rag",
        "intent": "informational", "target_questions": ["How does local hybrid RAG work?"],
        "target_entities": ["SQLite", "Ollama"],
    })
    assert br.status_code == 200 and br.json()["brief"]["id"] == "SEO-001"
    assert client.patch("/api/seo/briefs/SEO-001/status", json={"status": "optimized"}).status_code == 200

    board_path = area_store_path("knowledge_base", "work_board.json", tmp_path)
    board_path.parent.mkdir(parents=True, exist_ok=True)
    board_path.write_text(json.dumps({"tasks": [{"id": "tsk_keep", "title": "Keep Me"}]}), encoding="utf-8")
    pushed = client.post("/api/seo/briefs/SEO-001/push-task")
    assert pushed.status_code == 200 and pushed.json()["task_id"].startswith("tsk_")
    tasks = json.loads(board_path.read_text(encoding="utf-8"))["tasks"]
    assert len(tasks) == 2 and any("[SEO-001]" in t["title"] for t in tasks)

    llms = client.get("/api/seo/llms.txt").text
    assert "# REALM Docs" in llms and "Hybrid RAG Privacy Guide" in llms
    assert "Hybrid RAG Privacy Guide" in client.get("/api/seo/report.md").text
    assert "User-agent: OAI-SearchBot" in client.get("/api/seo/robots-snippet?allow_search=true&allow_training=false").json()["robots_snippet"]

    assert client.delete("/api/seo/briefs/SEO-001").status_code == 200
    assert client.delete("/api/seo/briefs/SEO-999").status_code == 404

    # Symlink guard
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    vault = tmp_path / "vault"
    sp = area_store_path("knowledge_base", "seo_studio.json", vault)
    sp.parent.mkdir(parents=True, exist_ok=True)
    sp.symlink_to(outside)
    assert _client(vault).get("/api/seo").status_code == 400
