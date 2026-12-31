"""Regression tests ensuring expired proposals cannot be approved."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src import proposals


def test_decide_purges_expired_before_approving(tmp_path: Path, monkeypatch) -> None:
    db = tmp_path / "proposals.db"
    monkeypatch.setenv("CASELINKER_PROPOSALS_DB", str(db))

    now = datetime.now(timezone.utc)
    past = (now - timedelta(days=1)).isoformat()
    future = (now + timedelta(days=14)).isoformat()

    conn = sqlite3.connect(db)
    conn.execute(
        """
        CREATE TABLE proposals (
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
    conn.execute(
        "INSERT INTO proposals (subject, payload, status, created_at, expires_at, client_ip) VALUES (?, ?, 'pending', ?, ?, ?)",
        ("expired", json.dumps({"subject": "expired"}), past, past, "127.0.0.1"),
    )
    conn.execute(
        "INSERT INTO proposals (subject, payload, status, created_at, expires_at, client_ip) VALUES (?, ?, 'pending', ?, ?, ?)",
        ("fresh", json.dumps({"subject": "fresh"}), now.isoformat(), future, "127.0.0.1"),
    )
    conn.commit()
    conn.close()

    assert proposals.decide(1, "approve") is False
    assert proposals.decide(2, "approve") is True


def test_decide_invalid_decision_returns_false_without_mutating(tmp_path: Path, monkeypatch) -> None:
    db = tmp_path / "proposals.db"
    monkeypatch.setenv("CASELINKER_PROPOSALS_DB", str(db))
    assert proposals.decide(1, "invalid") is False
    assert not db.exists()
