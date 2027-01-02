"""Tests that _connect_ro properly URI-encodes SQLite paths and stays read-only."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from caselinker_mcp.clean_and_validate import _connect_ro


class TestConnectRoUriEncoding(unittest.TestCase):
    def test_special_chars_in_db_path_open_exact_file_read_only(self) -> None:
        for name in ("cases#frag.db", "cases?mode=rw.db", "cases%20name.db"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                db = Path(tmp) / name
                writer = sqlite3.connect(db)
                writer.execute("CREATE TABLE cases (id TEXT)")
                writer.execute("INSERT INTO cases VALUES ('ok')")
                writer.commit()
                writer.close()

                conn = _connect_ro(db)
                try:
                    rows = conn.execute("SELECT id FROM cases").fetchall()
                    self.assertEqual([r["id"] for r in rows], ["ok"])
                    with self.assertRaises(sqlite3.OperationalError):
                        conn.execute("CREATE TABLE should_fail (x INT)")
                finally:
                    conn.close()

                # Ensure no stray truncated file was created by unencoded '#'.
                self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), [name])


if __name__ == "__main__":
    unittest.main()
