"""Proposal queue. A separate database from the corpus. Never caselinker.db."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"Non-finite JSON constant not allowed: {value}")



PENDING_CAP = 50
EXPIRY_DAYS = 14
MAX_BODY = 8192
ALLOWED_KEYS = {
    "subject",
    "source_digest",
    "graph_digest",
    "caselinker_version",
    "model_versions",
    "python",
    "signature",
    "signer",
}


def enabled() -> bool:
    return os.environ.get("PROPOSALS_ENABLED", "").strip().lower() in {"1", "true", "yes"}


def db_path() -> str:
    return os.environ.get("CASELINKER_PROPOSALS_DB", "").strip()


def admin_token() -> str:
    return os.environ.get("PROPOSALS_ADMIN_TOKEN", "").strip()


def _connect(path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(path, timeout=15.0)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS proposals (
                id INTEGER PRIMARY KEY,
                subject TEXT NOT NULL,
                payload TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                client_ip TEXT
            )
            """
        )
        return conn
    except Exception:
        conn.close()
        raise


def _now() -> datetime:
    return datetime.now(timezone.utc)


def purge_expired(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM proposals WHERE expires_at < ?", (_now().isoformat(),))


def pending_count(conn: sqlite3.Connection) -> int:
    purge_expired(conn)
    row = conn.execute("SELECT COUNT(*) FROM proposals WHERE status = 'pending'").fetchone()
    return int(row[0])


def insert_proposal(payload: dict, client_ip: str) -> int:
    path = db_path()
    if not path:
        raise RuntimeError("CASELINKER_PROPOSALS_DB is not set")
    conn = _connect(path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        if pending_count(conn) >= PENDING_CAP:
            conn.commit()
            raise OverflowError("review queue is full")
        created = _now()
        expires = created + timedelta(days=EXPIRY_DAYS)
        cur = conn.execute(
            """
            INSERT INTO proposals (subject, payload, status, created_at, expires_at, client_ip)
            VALUES (?, ?, 'pending', ?, ?, ?)
            """,
            (
                payload["subject"],
                json.dumps(payload, sort_keys=True, allow_nan=False),
                created.isoformat(),
                expires.isoformat(),
                client_ip,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_pending() -> list[dict]:
    path = db_path()
    if not path:
        return []
    conn = _connect(path)
    try:
        purge_expired(conn)
        conn.commit()
        rows = conn.execute(
            "SELECT id, payload, status, created_at, expires_at FROM proposals WHERE status = 'pending' ORDER BY id"
        ).fetchall()
        out = []
        for row in rows:
            try:
                item = json.loads(row["payload"], parse_constant=_reject_json_constant)
            except (json.JSONDecodeError, TypeError, ValueError):
                continue
            if not isinstance(item, dict):
                continue
            item["id"] = row["id"]
            item["status"] = row["status"]
            item["created_at"] = row["created_at"]
            item["expires_at"] = row["expires_at"]
            out.append(item)
        return out
    finally:
        conn.close()


def decide(proposal_id: int, decision: str) -> bool:
    if decision not in {"reject", "approve"}:
        return False
    path = db_path()
    if not path:
        return False
    conn = _connect(path)
    try:
        purge_expired(conn)
        if decision == "reject":
            cur = conn.execute("DELETE FROM proposals WHERE id = ?", (proposal_id,))
        else:
            cur = conn.execute(
                "UPDATE proposals SET status = 'approved' WHERE id = ? AND status = 'pending'",
                (proposal_id,),
            )
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()
