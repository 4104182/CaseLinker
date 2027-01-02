"""Tests for read-only SQLite URI encoding and connection closing in audit_graphs.py."""

from __future__ import annotations

import importlib.util
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ontology_audit" / "audit_graphs.py"
_SPEC = importlib.util.spec_from_file_location("audit_graphs", _SCRIPT)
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


class _FakePool:
    def __init__(self, *_args, **_kwargs) -> None:
        pass

    def __enter__(self) -> "_FakePool":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def map(self, _fn, ids, chunksize=1):
        return [{} for _ in ids]


class TestAuditGraphsSqlite(unittest.TestCase):
    def test_missing_db_does_not_create_empty_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            missing = Path(td) / "missing.db"
            out = Path(td) / "terms.json"
            with (
                mock.patch.dict(os.environ, {"CASELINKER_DB": str(missing)}, clear=False),
                mock.patch("sys.argv", ["audit_graphs.py", "terms", "--out", str(out)]),
            ):
                with self.assertRaises(sqlite3.OperationalError):
                    _MOD.main()
            self.assertFalse(missing.exists())
            self.assertFalse(out.exists())

    def test_closes_connection_and_handles_special_chars_path(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            special_dir = Path(td) / "db#hash?query"
            special_dir.mkdir()
            db_path = special_dir / "cases%1.db"
            out = Path(td) / "terms.json"
            raw = sqlite3.connect(db_path)
            raw.execute("CREATE TABLE cases (id TEXT)")
            raw.execute("INSERT INTO cases VALUES ('c1')")
            raw.commit()
            raw.close()

            opened: list[_TrackingConn] = []
            real_connect = sqlite3.connect

            def tracking_connect(*args, **kwargs):
                c = _TrackingConn(real_connect(*args, **kwargs))
                opened.append(c)
                return c

            with (
                mock.patch.dict(os.environ, {"CASELINKER_DB": str(db_path)}, clear=False),
                mock.patch.object(_MOD.sqlite3, "connect", side_effect=tracking_connect),
                mock.patch.object(_MOD.mp, "Pool", _FakePool),
                mock.patch("sys.argv", ["audit_graphs.py", "terms", "--out", str(out)]),
            ):
                rc = _MOD.main()

            self.assertEqual(rc, 0)
            self.assertEqual(len(opened), 1)
            self.assertTrue(opened[0].closed)


if __name__ == "__main__":
    unittest.main()
