"""Atomic SQLite cross-process & restart-persistent quota store for REALM_MODE=public."""

from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS daily_global (day TEXT PRIMARY KEY, req_count INTEGER NOT NULL, cost_usd REAL NOT NULL);
CREATE TABLE IF NOT EXISTS daily_ip (day TEXT NOT NULL, ip_hash TEXT NOT NULL, req_count INTEGER NOT NULL, PRIMARY KEY (day, ip_hash));
CREATE TABLE IF NOT EXISTS minute_hits (id INTEGER PRIMARY KEY AUTOINCREMENT, ip_hash TEXT NOT NULL, ts REAL NOT NULL);
CREATE INDEX IF NOT EXISTS idx_minute_hits_ip_ts ON minute_hits (ip_hash, ts);
"""


def _guard_path(db_path: Path) -> Path:
    if db_path.is_symlink() or db_path.parent.is_symlink():
        raise ValueError("Public quota database path cannot be a symbolic link.")
    return db_path.resolve()


def _connect(db_path: Path) -> sqlite3.Connection:
    _guard_path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=5.0, isolation_level=None)
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


def _chmod_db_files(db_path: Path) -> None:
    if os.name == "nt":
        return
    for candidate in (db_path, Path(f"{db_path}-wal"), Path(f"{db_path}-shm")):
        if candidate.is_file() and not candidate.is_symlink():
            with suppress(OSError):
                os.chmod(candidate, 0o600)


def init_store(db_path: Path) -> Path:
    """Create schema, ensure persistent IP salt, and lock permissions to 0600 on POSIX."""
    conn = _connect(db_path)
    try:
        conn.executescript(_SCHEMA)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT value FROM meta WHERE key = 'ip_salt'").fetchone()
        if row is None:
            conn.execute("INSERT INTO meta (key, value) VALUES ('ip_salt', ?)", (secrets.token_hex(16),))
        conn.execute("COMMIT")
    except Exception:
        with suppress(sqlite3.Error):
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()
        _chmod_db_files(db_path)
    return db_path


def _resolve_salt(conn: sqlite3.Connection) -> str:
    if env_salt := os.environ.get("REALM_IP_SALT", "").strip():
        return env_salt
    row = conn.execute("SELECT value FROM meta WHERE key = 'ip_salt'").fetchone()
    if row is not None and row[0]:
        return str(row[0])
    salt = secrets.token_hex(16)
    conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('ip_salt', ?)", (salt,))
    return salt


def _hash_ip(conn: sqlite3.Connection, client_ip: str) -> str:
    salt = _resolve_salt(conn)
    return hashlib.sha256(f"{salt}:{client_ip.strip() or 'unknown'}".encode()).hexdigest()[:24]


def reserve(db_path: Path, *, client_ip: str, est_cost_usd: float, ip_rpm: int, ip_daily: int, global_daily: int, global_usd: float, now: float) -> tuple[str | None, str]:
    """Atomically verify & reserve per-IP RPM, per-IP daily, and global daily count/USD budget."""
    today, cutoff, cost = datetime.fromtimestamp(now, UTC).date().isoformat(), now - 60.0, max(0.0, float(est_cost_usd))
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        ip_key = _hash_ip(conn, client_ip)
        conn.execute("DELETE FROM minute_hits WHERE ts <= ?", (cutoff,))
        rpm_row = conn.execute("SELECT COUNT(*) FROM minute_hits WHERE ip_hash = ? AND ts > ?", (ip_key, cutoff)).fetchone()
        if int(rpm_row[0] if rpm_row else 0) >= ip_rpm:
            conn.execute("ROLLBACK")
            return f"Rate limit reached ({ip_rpm} AI answers/minute). Instant search remains available.", ""
        ip_row = conn.execute("SELECT req_count FROM daily_ip WHERE day = ? AND ip_hash = ?", (today, ip_key)).fetchone()
        if (int(ip_row[0]) if ip_row else 0) >= ip_daily:
            conn.execute("ROLLBACK")
            return f"Daily visitor limit reached ({ip_daily} AI answers/day). Instant search remains available.", ""
        g_row = conn.execute("SELECT req_count, cost_usd FROM daily_global WHERE day = ?", (today,)).fetchone()
        g_count, g_usd = (int(g_row[0]), float(g_row[1])) if g_row else (0, 0.0)
        if global_daily == 0 or g_count >= global_daily or round(g_usd + cost, 8) > global_usd:
            conn.execute("ROLLBACK")
            return "Daily public AI budget reached. Showing instant search results instead.", ""
        conn.execute("INSERT INTO minute_hits (ip_hash, ts) VALUES (?, ?)", (ip_key, now))
        conn.execute("INSERT INTO daily_ip (day, ip_hash, req_count) VALUES (?, ?, 1) ON CONFLICT(day, ip_hash) DO UPDATE SET req_count = req_count + 1", (today, ip_key))
        conn.execute("INSERT INTO daily_global (day, req_count, cost_usd) VALUES (?, 1, ?) ON CONFLICT(day) DO UPDATE SET req_count = req_count + 1, cost_usd = ROUND(cost_usd + ?, 8)", (today, round(cost, 8), round(cost, 8)))
        conn.execute("DELETE FROM daily_ip WHERE day < ?", (today,))
        conn.execute("COMMIT")
        return None, today
    except Exception:
        with suppress(sqlite3.Error):
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()
        _chmod_db_files(db_path)


def reconcile(db_path: Path, *, day: str, reserved_usd: float, actual_usd: float, failed: bool = False) -> None:
    """Reconcile observed output USD cost (or refund global daily count/USD on provider error; keeps RPM hit)."""
    delta_usd = (0.0 - max(0.0, reserved_usd)) if failed else (max(0.0, actual_usd) - max(0.0, reserved_usd))
    delta_cnt = -1 if failed else 0
    if delta_cnt == 0 and abs(delta_usd) < 1e-12:
        return
    conn = _connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("UPDATE daily_global SET req_count = MAX(0, req_count + ?), cost_usd = MAX(0.0, ROUND(cost_usd + ?, 8)) WHERE day = ?", (delta_cnt, round(delta_usd, 8), day))
        conn.execute("COMMIT")
    except Exception:
        with suppress(sqlite3.Error):
            conn.execute("ROLLBACK")
    finally:
        conn.close()
        _chmod_db_files(db_path)
