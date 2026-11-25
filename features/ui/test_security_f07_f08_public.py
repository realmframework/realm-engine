"""Adversarial & regression tests for F-07 (Public proxy trust) & F-08 (atomic shared SQLite public quota)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from core import contracts, public_quota_store
from features.ui import app as ui_app
from features.ui import public_proxy, public_rate_limit


def _fake_request(peer: str, xff: list[str] | None = None) -> SimpleNamespace:
    vals = xff or []

    class _Headers:
        def getlist(self, key: str) -> list[str]:
            return vals if key.lower() == "x-forwarded-for" else []

    return SimpleNamespace(client=SimpleNamespace(host=peer), headers=_Headers())


def test_f07_blanket_private_peers_cannot_spoof_xff_and_explicit_allowlist_works(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("REALM_PUBLIC_TRUSTED_PROXIES", raising=False)
    # Attack: private RFC 1918 peers are NOT trusted unless explicitly allowlisted
    for priv_peer in ("192.168.1.77", "10.0.0.5", "172.16.0.9"):
        req = _fake_request(priv_peer, ["198.51.100.1, 203.0.113.99"])
        assert public_proxy.client_ip(req, trust_proxy=True, trusted_hops=1) == priv_peer  # type: ignore[arg-type]

    # Legitimate: exact allowlisted proxy IP/CIDR IS trusted and extracts rightmost Nth hop
    nets = public_proxy.parse_trusted_proxies(["10.0.0.5/32"])
    assert public_proxy.client_ip(_fake_request("10.0.0.5", ["1.1.1.1, 203.0.113.5"]), trust_proxy=True, trusted_hops=1, trusted_nets=nets) == "203.0.113.5"  # type: ignore[arg-type]
    assert public_proxy.client_ip(_fake_request("10.0.0.5", ["198.51.100.7, 203.0.113.5"]), trust_proxy=True, trusted_hops=2, trusted_nets=nets) == "198.51.100.7"  # type: ignore[arg-type]
    # Unlisted peer on same subnet is still untrusted
    assert public_proxy.client_ip(_fake_request("10.0.0.6", ["203.0.113.5"]), trust_proxy=True, trusted_hops=1, trusted_nets=nets) == "10.0.0.6"  # type: ignore[arg-type]

    # Malformed XFF, insufficient hop count, or multiple XFF headers fail closed to direct peer
    assert public_proxy.client_ip(_fake_request("10.0.0.5", ["not-an-ip"]), trust_proxy=True, trusted_hops=1, trusted_nets=nets) == "10.0.0.5"  # type: ignore[arg-type]
    assert public_proxy.client_ip(_fake_request("10.0.0.5", ["203.0.113.5"]), trust_proxy=True, trusted_hops=2, trusted_nets=nets) == "10.0.0.5"  # type: ignore[arg-type]
    assert public_proxy.client_ip(_fake_request("10.0.0.5", ["203.0.113.1", "203.0.113.2"]), trust_proxy=True, trusted_hops=1, trusted_nets=nets) == "10.0.0.5"  # type: ignore[arg-type]

    # Duplicate X-Forwarded-For HTTP headers rejected with 400 at ASGI public_body_guard
    vault = tmp_path / "guides"
    vault.mkdir()
    (vault / "a.md").write_text("# Doc\n## Body\nHello world.\n", encoding="utf-8")
    monkeypatch.setenv("REALM_PUBLIC_AREAS", "guides")
    pub = TestClient(ui_app.build_public_app(data_dir=tmp_path))
    r_dup = pub.get("/api/public/search", headers=[("x-forwarded-for", "1.1.1.1"), ("x-forwarded-for", "2.2.2.2")])
    assert r_dup.status_code == 400


def test_f08_shared_sqlite_quota_survives_restart_workers_concurrency_and_reconciles(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    vault = tmp_path / "guides"
    vault.mkdir()
    (vault / "guide.md").write_text("---\ntitle: Guide\n---\n\n## Intro\nHybrid retrieval combines BM25 lexical matching with dense vector similarity and reciprocal rank fusion.\n", encoding="utf-8")
    quota_db = tmp_path / "shared_quota.sqlite3"
    monkeypatch.setenv("REALM_PUBLIC_AREAS", "guides")
    monkeypatch.setenv("REALM_PUBLIC_QUOTA_DB", str(quota_db))
    monkeypatch.setenv("REALM_PUBLIC_IP_RPM", "10")
    monkeypatch.setenv("REALM_PUBLIC_IP_DAILY", "10")
    monkeypatch.setenv("REALM_PUBLIC_DAILY_LIMIT", "2")
    monkeypatch.setenv("REALM_PUBLIC_DAILY_USD", "1.0")
    tutor_calls: list[str] = []
    monkeypatch.setattr(ui_app, "run_tutor", lambda q, *_a, **_kw: tutor_calls.append(str(q)) or contracts.TutorResponse(answer="Grounded answer.", cited_titles=["Guide"], knowledge_gap_detected=False, recommended_topics=[]))

    # Two independent worker app instances share ONE SQLite quota DB
    worker1 = TestClient(ui_app.build_public_app(data_dir=tmp_path))
    worker2 = TestClient(ui_app.build_public_app(data_dir=tmp_path))
    assert worker1.get("/api/public/health").json()["quota_scope"] == "shared_sqlite"

    r1 = worker1.post("/api/public/ask", json={"query": "Hybrid retrieval"})
    r2 = worker2.post("/api/public/ask", json={"query": "Hybrid retrieval"})
    assert r1.status_code == 200 and r1.json()["tutor"]["answer"] == "Grounded answer."
    assert r2.status_code == 200 and r2.json()["tutor"]["answer"] == "Grounded answer."
    assert len(tutor_calls) == 2

    # Simulated restart: a brand-new app instance sees exhausted daily limit (does NOT reset!)
    restarted = TestClient(ui_app.build_public_app(data_dir=tmp_path))
    r3 = restarted.post("/api/public/ask", json={"query": "Hybrid retrieval"})
    assert r3.status_code == 200 and r3.headers.get("x-realm-fallback") == "quota_limit" and len(tutor_calls) == 2

    # Concurrent atomicity: 8 simultaneous reservations against global_daily=3 allow EXACTLY 3
    conc_db = tmp_path / "concurrent.sqlite3"
    lim_a = public_rate_limit.create_sqlite_limiter(conc_db, ip_rpm=20, ip_daily=20, global_daily=3, global_usd=10.0)
    lim_b = public_rate_limit.create_sqlite_limiter(conc_db, ip_rpm=20, ip_daily=20, global_daily=3, global_usd=10.0)
    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(lambda i: (lim_a if i % 2 == 0 else lim_b)(f"198.51.100.{i}", 0.01), range(8)))
    assert outcomes.count(None) == 3 and len([x for x in outcomes if x is not None]) == 5

    # Provider failure refunds global daily budget while retaining per-IP RPM hit; read-only fallback works when DB unset
    fail_db = tmp_path / "fail.sqlite3"
    lim_f = public_rate_limit.create_sqlite_limiter(fail_db, ip_rpm=1, ip_daily=5, global_daily=1, global_usd=1.0)
    assert lim_f("203.0.113.10", 0.5) is None
    public_rate_limit.reconcile_quota(lim_f, "203.0.113.10", 0.5, 0.0, failed=True)
    # Same IP is still RPM-limited, while another IP can use the refunded global slot
    assert lim_f("203.0.113.10", 0.1) is not None
    assert lim_f("203.0.113.11", 0.5) is None

    # Explicit REALM_PUBLIC_QUOTA_DB symlink fails closed at startup; unavailable default SQLite fails closed to search-only ($0 AI)
    link_db = tmp_path / "bad_link.sqlite3"
    link_db.symlink_to(quota_db)
    with pytest.raises(ValueError):
        public_rate_limit.build_public_limiter({"quota_db": str(link_db)})

    monkeypatch.delenv("REALM_PUBLIC_QUOTA_DB", raising=False)
    monkeypatch.delenv("REALM_PUBLIC_ALLOW_MEMORY_QUOTA", raising=False)
    import sqlite3
    monkeypatch.setattr(public_quota_store, "init_store", lambda _p: (_ for _ in ()).throw(sqlite3.OperationalError("readonly db")))
    fc_app = TestClient(ui_app.build_public_app(data_dir=tmp_path))
    assert fc_app.get("/api/public/health").json()["quota_scope"] == "fail_closed_search_only"
    assert fc_app.get("/api/public/search", params={"q": "Hybrid retrieval"}).status_code == 200
    r_fc = fc_app.post("/api/public/ask", json={"query": "Hybrid retrieval"})
    assert r_fc.status_code == 200 and r_fc.headers.get("x-realm-fallback") == "quota_limit"
    assert r_fc.json()["fallback_mode"] == "search_only" and len(tutor_calls) == 2

    # Process-local memory limiter requires explicit operator opt-in (REALM_PUBLIC_ALLOW_MEMORY_QUOTA=1)
    monkeypatch.setenv("REALM_PUBLIC_ALLOW_MEMORY_QUOTA", "1")
    mem_lim = public_rate_limit.build_public_limiter({}, data_dir=tmp_path)
    assert getattr(mem_lim, "scope", "") == "process_local"
