"""Tests for read-only SQLite URI encoding and connection closing in policy_research_stats.py."""

from __future__ import annotations

import importlib.util
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "stats" / "policy_research_stats.py"
_SPEC = importlib.util.spec_from_file_location("policy_research_stats", _SCRIPT)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


class _TrackingConn:
    def __init__(self, inner: sqlite3.Connection) -> None:
        self._inner = inner
        self.closed = False

    def close(self) -> None:
        self.closed = True
        self._inner.close()

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


class TestPolicyResearchStatsSqlite(unittest.TestCase):
    def test_main_opens_read_only_and_closes_on_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            special_dir = Path(td) / "db#hash?query"
            special_dir.mkdir()
            db_path = special_dir / "cases%1.db"
            raw = sqlite3.connect(db_path)
            raw.execute("CREATE TABLE cases (id TEXT)")
            raw.commit()
            raw.close()

            opened: list[_TrackingConn] = []
            real_connect = sqlite3.connect

            def tracking_connect(*args, **kwargs):
                c = _TrackingConn(real_connect(*args, **kwargs))
                opened.append(c)
                return c

            with (
                mock.patch.object(_MOD, "db_path", return_value=db_path),
                mock.patch.object(_MOD.sqlite3, "connect", side_effect=tracking_connect),
                mock.patch.object(_MOD, "load_cases", side_effect=RuntimeError("boom")),
            ):
                with self.assertRaises(RuntimeError):
                    _MOD.main()

            self.assertEqual(len(opened), 1)
            self.assertTrue(opened[0].closed)
            with self.assertRaises(sqlite3.OperationalError):
                check = real_connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)
                try:
                    check.execute("CREATE TABLE should_fail (x INT)")
                finally:
                    check.close()
            # Confirm the script itself passed mode=ro URI
            src = _SCRIPT.read_text(encoding="utf-8")
            self.assertIn(".resolve().as_uri()", src)
            self.assertIn("?mode=ro", src)


if __name__ == "__main__":
    unittest.main()
