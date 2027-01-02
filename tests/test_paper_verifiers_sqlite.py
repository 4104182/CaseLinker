"""Tests for read-only SQLite URI and cache eviction in scripts/verify/paper/verifiers.py."""

from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
PAPER_DIR = REPO_ROOT / "scripts" / "verify" / "paper"
if str(PAPER_DIR) not in sys.path:
    sys.path.insert(0, str(PAPER_DIR))

import verifiers  # noqa: E402


class TestPaperVerifiersSqlite(unittest.TestCase):
    def _make_ctx(self, db_path: Path) -> verifiers.VerifyContext:
        return verifiers.VerifyContext(
            root=db_path.parent,
            db_path=db_path,
            paper_text="",
            platform_affordance_evidence_candidates={},
            platform_affordance_evidence_records=[],
        )

    def test_db_opens_read_only_encoded_uri(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "cases #1?x=2%3.db"
            c = sqlite3.connect(str(db_path))
            c.execute("CREATE TABLE cases (id TEXT)")
            c.commit()
            c.close()

            seen = []
            real_connect = sqlite3.connect

            def _spy_connect(dsn, *args, **kwargs):
                seen.append((dsn, kwargs.get("uri")))
                return real_connect(dsn, *args, **kwargs)

            ctx = self._make_ctx(db_path)
            with mock.patch.object(verifiers.sqlite3, "connect", side_effect=_spy_connect):
                conn = ctx.db()
                try:
                    with self.assertRaises(sqlite3.OperationalError):
                        conn.execute("CREATE TABLE should_fail (x INT)")
                finally:
                    verifiers._close_ctx(ctx)

            self.assertEqual(seen, [(f"{db_path.resolve().as_uri()}?mode=ro", True)])

    def test_close_ctx_evicts_connection_from_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "plain.db"
            c = sqlite3.connect(str(db_path))
            c.execute("CREATE TABLE cases (id TEXT)")
            c.commit()
            c.close()

            ctx = self._make_ctx(db_path)
            ctx.db()
            verifiers._close_ctx(ctx)
            self.assertNotIn("conn", ctx.cache)

            # Reopening after close should succeed cleanly.
            conn2 = ctx.db()
            try:
                self.assertEqual(conn2.execute("SELECT COUNT(*) FROM cases").fetchone()[0], 0)
            finally:
                verifiers._close_ctx(ctx)


if __name__ == "__main__":
    unittest.main()
