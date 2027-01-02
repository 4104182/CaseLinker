"""Tests for src/proposals.py reliability and JSON/cap handling."""

from __future__ import annotations

import importlib.util
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SPEC = importlib.util.spec_from_file_location("caselinker_proposals", _REPO_ROOT / "src" / "proposals.py")
assert _SPEC and _SPEC.loader
proposals = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(proposals)


class TestProposalsReliability(unittest.TestCase):
    def test_list_pending_skips_corrupt_and_non_dict_payloads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "proposals.db")
            with mock.patch.dict(os.environ, {"CASELINKER_PROPOSALS_DB": db}):
                proposals.insert_proposal({"subject": "valid"}, "127.0.0.1")
                conn = sqlite3.connect(db)
                conn.execute(
                    "INSERT INTO proposals (subject, payload, status, created_at, expires_at, client_ip) "
                    "VALUES ('bad', '{not-json', 'pending', '2026-01-01T00:00:00+00:00', '2099-01-01T00:00:00+00:00', '1.1.1.1')"
                )
                conn.execute(
                    "INSERT INTO proposals (subject, payload, status, created_at, expires_at, client_ip) "
                    "VALUES ('list', '[\"not-a-dict\"]', 'pending', '2026-01-01T00:00:00+00:00', '2099-01-01T00:00:00+00:00', '1.1.1.1')"
                )
                conn.execute(
                    "INSERT INTO proposals (subject, payload, status, created_at, expires_at, client_ip) "
                    "VALUES ('nan', '{\"subject\":\"x\",\"v\":NaN}', 'pending', '2026-01-01T00:00:00+00:00', '2099-01-01T00:00:00+00:00', '1.1.1.1')"
                )
                conn.commit()
                conn.close()

                pending = proposals.list_pending()
                self.assertEqual([item["subject"] for item in pending], ["valid"])

    def test_insert_proposal_commits_expired_purge_even_when_full(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "proposals.db")
            with mock.patch.dict(os.environ, {"CASELINKER_PROPOSALS_DB": db}):
                proposals.insert_proposal({"subject": "init"}, "127.0.0.1")
                conn = sqlite3.connect(db)
                for i in range(proposals.PENDING_CAP - 1):
                    conn.execute(
                        "INSERT INTO proposals (subject, payload, status, created_at, expires_at, client_ip) "
                        "VALUES (?, '{\"subject\":\"ok\"}', 'pending', '2026-01-01T00:00:00+00:00', '2099-01-01T00:00:00+00:00', '1.1.1.1')",
                        (f"s{i}",),
                    )
                conn.execute(
                    "INSERT INTO proposals (subject, payload, status, created_at, expires_at, client_ip) "
                    "VALUES ('expired', '{\"subject\":\"old\"}', 'pending', '2020-01-01T00:00:00+00:00', '2020-01-02T00:00:00+00:00', '1.1.1.1')"
                )
                conn.commit()
                conn.close()

                with self.assertRaises(OverflowError):
                    proposals.insert_proposal({"subject": "overflow"}, "127.0.0.1")

                conn = sqlite3.connect(db)
                try:
                    expired_left = conn.execute(
                        "SELECT COUNT(*) FROM proposals WHERE subject = 'expired'"
                    ).fetchone()[0]
                finally:
                    conn.close()
                self.assertEqual(expired_left, 0)

    def test_insert_proposal_uses_begin_immediate(self) -> None:
        src = (_REPO_ROOT / "src" / "proposals.py").read_text(encoding="utf-8")
        self.assertIn("BEGIN IMMEDIATE", src)


if __name__ == "__main__":
    unittest.main()
