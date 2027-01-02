"""Tests that run/redis_cache.get_case_count closes SQLite connections on error."""

from __future__ import annotations

import importlib.util
import sqlite3
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SPEC = importlib.util.spec_from_file_location("caselinker_redis_cache", _REPO_ROOT / "run" / "redis_cache.py")
assert _SPEC and _SPEC.loader
redis_cache = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(redis_cache)


class _FailingCursor:
    def execute(self, _sql: str) -> None:
        raise sqlite3.OperationalError("no such table: cases")


class _TrackingConn:
    def __init__(self) -> None:
        self.closed = False

    def cursor(self) -> _FailingCursor:
        return _FailingCursor()

    def close(self) -> None:
        self.closed = True


class TestRedisCacheConnClose(unittest.TestCase):
    def test_get_case_count_closes_connection_on_query_error(self) -> None:
        conn = _TrackingConn()
        with mock.patch("sqlite3.connect", return_value=conn):
            count = redis_cache.get_case_count(SimpleNamespace(db_path="/tmp/fake.db"))
        self.assertEqual(count, 0)
        self.assertTrue(conn.closed, "SQLite connection leaked when query raised")


if __name__ == "__main__":
    unittest.main()
