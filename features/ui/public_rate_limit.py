"""Privacy-preserving per-IP & global daily quota guard (atomic SQLite store + fail-closed default)."""

from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
import time
from collections.abc import Callable
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from threading import RLock

from core import public_quota_store as pqs
from core.logging_config import get_logger

QuotaChecker = Callable[[str, float], str | None]
MAX_TRACKED_IPS = 4096
_PROCESS_SALT = secrets.token_hex(16)


def hash_client_ip(client_ip: str, salt: str = "") -> str:
    """Hash visitor IPs before tracking so raw IP addresses are never stored."""
    effective_salt = salt or os.environ.get("REALM_IP_SALT") or _PROCESS_SALT
    return hashlib.sha256(f"{effective_salt}:{client_ip.strip() or 'unknown'}".encode()).hexdigest()[:24]


def create_memory_limiter(
    ip_rpm: int = 5, ip_daily: int = 25, global_daily: int = 300,
    global_usd: float = 1.0, clock: Callable[[], float] = time.time,
) -> QuotaChecker:
    """Atomic in-memory per-IP sliding window + UTC daily global budget guard (single-worker opt-in)."""
    lock = RLock()
    state: dict[str, object] = {"day": "", "global_count": 0, "global_usd": 0.0}
    ip_minutes: dict[str, list[float]] = {}
    ip_days: dict[str, int] = {}

    def check(client_ip: str, est_cost_usd: float) -> str | None:
        now = clock()
        today = datetime.fromtimestamp(now, UTC).date().isoformat()
        ip_key = hash_client_ip(client_ip)
        with lock:
            if state["day"] != today:
                state.update(day=today, global_count=0, global_usd=0.0)
                ip_days.clear()
            if len(ip_minutes) >= MAX_TRACKED_IPS:
                for key in [k for k, ts in ip_minutes.items() if not any(t > now - 60 for t in ts)]:
                    ip_minutes.pop(key, None)
                while len(ip_minutes) >= MAX_TRACKED_IPS and ip_key not in ip_minutes:
                    ip_minutes.pop(next(iter(ip_minutes)), None)
            recent = [t for t in ip_minutes.get(ip_key, []) if t > now - 60]
            if len(recent) >= ip_rpm:
                return f"Rate limit reached ({ip_rpm} AI answers/minute). Instant search remains available."
            used_ip = ip_days.get(ip_key, 0)
            if used_ip >= ip_daily:
                return f"Daily visitor limit reached ({ip_daily} AI answers/day). Instant search remains available."
            g_count, g_usd = int(str(state["global_count"])), float(str(state["global_usd"]))
            if global_daily == 0 or g_count >= global_daily or round(g_usd + est_cost_usd, 8) > global_usd:
                return "Daily public AI budget reached. Showing instant search results instead."
            ip_minutes[ip_key] = [*recent, now]
            if ip_key not in ip_days and len(ip_days) >= MAX_TRACKED_IPS:
                ip_days.pop(next(iter(ip_days)), None)
            ip_days[ip_key] = used_ip + 1
            state["global_count"] = g_count + 1
            state["global_usd"] = round(g_usd + est_cost_usd, 8)
            return None

    def _reconcile(_client_ip: str, reserved_usd: float, actual_usd: float, *, failed: bool = False) -> None:
        with lock:
            g_count, g_usd = int(str(state["global_count"])), float(str(state["global_usd"]))
            delta_usd = (0.0 - max(0.0, reserved_usd)) if failed else (max(0.0, actual_usd) - max(0.0, reserved_usd))
            state["global_usd"] = max(0.0, round(g_usd + delta_usd, 8))
            if failed:
                state["global_count"] = max(0, g_count - 1)

    check.reconcile = _reconcile  # type: ignore[attr-defined]
    check.scope = "process_local"  # type: ignore[attr-defined]
    return check


def create_fail_closed_limiter() -> QuotaChecker:
    """Fail-closed limiter that blocks all paid AI/embedding calls while keeping $0 search online."""
    def check(_client_ip: str, _est_cost_usd: float) -> str | None:
        return "Public AI quota store unavailable; AI answers are disabled (instant search remains available)."

    check.scope = "fail_closed_search_only"  # type: ignore[attr-defined]
    return check


def create_sqlite_limiter(
    db_path: Path, *, ip_rpm: int = 5, ip_daily: int = 25,
    global_daily: int = 300, global_usd: float = 1.0, clock: Callable[[], float] = time.time,
) -> QuotaChecker:
    """Atomic cross-process, restart-persistent SQLite quota guard for multi-worker public deployments."""
    resolved = pqs.init_store(db_path)

    def check(client_ip: str, est_cost_usd: float) -> str | None:
        try:
            denied, _day = pqs.reserve(
                resolved, client_ip=client_ip, est_cost_usd=est_cost_usd,
                ip_rpm=ip_rpm, ip_daily=ip_daily, global_daily=global_daily, global_usd=global_usd, now=clock(),
            )
            return denied
        except (sqlite3.Error, OSError, ValueError) as exc:
            get_logger("public").error("Public quota SQLite reserve failed (%s); failing closed to search-only mode", type(exc).__name__)
            return "Public AI quota store unavailable; AI answers are disabled (instant search remains available)."

    def _reconcile(_client_ip: str, reserved_usd: float, actual_usd: float, *, failed: bool = False) -> None:
        today = datetime.fromtimestamp(clock(), UTC).date().isoformat()
        with suppress(sqlite3.Error, OSError, ValueError):
            pqs.reconcile(resolved, day=today, reserved_usd=reserved_usd, actual_usd=actual_usd, failed=failed)

    check.reconcile = _reconcile  # type: ignore[attr-defined]
    check.scope = "shared_sqlite"  # type: ignore[attr-defined]
    return check


def reconcile_quota(limiter: QuotaChecker, client_ip: str, reserved_usd: float, actual_usd: float, *, failed: bool = False) -> None:
    """Invoke post-call cost reconciliation or failure refund when supported by the limiter."""
    fn = getattr(limiter, "reconcile", None)
    if callable(fn):
        fn(client_ip, reserved_usd, actual_usd, failed=failed)


def build_public_limiter(settings: dict[str, object], *, data_dir: Path | None = None) -> QuotaChecker:
    """Build atomic SQLite shared quota store; fail closed to search-only unless memory quota is explicitly opted in."""
    ip_rpm, ip_daily = int(str(settings.get("ip_rpm", 5))), int(str(settings.get("ip_daily", 25)))
    global_daily, global_usd = int(str(settings.get("global_daily", 300))), float(str(settings.get("global_usd", 1.0)))
    explicit = str(settings.get("quota_db") or os.environ.get("REALM_PUBLIC_QUOTA_DB", "")).strip()
    if explicit:
        return create_sqlite_limiter(Path(explicit).expanduser(), ip_rpm=ip_rpm, ip_daily=ip_daily, global_daily=global_daily, global_usd=global_usd)
    allow_mem = bool(settings.get("allow_memory_quota")) or os.environ.get("REALM_PUBLIC_ALLOW_MEMORY_QUOTA", "").strip().lower() in {"1", "true", "yes"}
    if data_dir is not None:
        try:
            return create_sqlite_limiter(data_dir / ".public_quota.sqlite3", ip_rpm=ip_rpm, ip_daily=ip_daily, global_daily=global_daily, global_usd=global_usd)
        except (OSError, ValueError, sqlite3.Error) as exc:
            if allow_mem:
                get_logger("public").warning("Public quota SQLite unavailable (%s); using explicitly opted-in single-worker memory limiter", type(exc).__name__)
                return create_memory_limiter(ip_rpm=ip_rpm, ip_daily=ip_daily, global_daily=global_daily, global_usd=global_usd)
            get_logger("public").error(
                "Public quota SQLite store unavailable (%s); failing closed to search-only mode ($0 AI spend). "
                "Set REALM_PUBLIC_QUOTA_DB to a writable path or REALM_PUBLIC_ALLOW_MEMORY_QUOTA=1 for single-worker ephemeral limits.",
                type(exc).__name__,
            )
            return create_fail_closed_limiter()
    if allow_mem:
        return create_memory_limiter(ip_rpm=ip_rpm, ip_daily=ip_daily, global_daily=global_daily, global_usd=global_usd)
    return create_fail_closed_limiter()
