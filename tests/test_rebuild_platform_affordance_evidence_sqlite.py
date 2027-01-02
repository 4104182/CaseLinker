"""Tests for read-only SQLite URI encoding and connection closing in rebuild_platform_affordance_evidence.py."""

from __future__ import annotations

import importlib.util
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run" / "rebuild_platform_affordance_evidence.py"
_SPEC = importlib.util.spec_from_file_location("rebuild_platform_affordance_evidence", _SCRIPT)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


class _TrackingConn:
    def __init__(self, inner: sqlite3.Connection) -> None:
        self._inner = inner
        self.closed = False

    def __enter__(self) -> "_TrackingConn":
        self._inner.__enter__()
        return self

    def __exit__(self, *args: object) -> bool | None:
        return self._inner.__exit__(*args)

    def close(self) -> None:
        self.closed = True
        self._inner.close()

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


class TestRebuildEvidenceSqlite(unittest.TestCase):
    def test_refresh_handles_special_chars_in_db_path_and_closes_conn(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ev_dir = root / "ontology" / "platform_affordance_evidence"
            ev_dir.mkdir(parents=True)
            ev_path = ev_dir / "platform_affordance_evidence.json"
            ev_path.write_text(json.dumps({"_meta": {}}), encoding="utf-8")

            special_dir = root / "db#hash?query"
            special_dir.mkdir()
            db_path = special_dir / "cases%1.db"
            raw_conn = sqlite3.connect(db_path)
            raw_conn.execute("CREATE TABLE cases (id TEXT)")
            raw_conn.commit()
            raw_conn.close()

            opened: list[_TrackingConn] = []
            real_connect = sqlite3.connect

            def tracking_connect(*args, **kwargs):
                conn = _TrackingConn(real_connect(*args, **kwargs))
                opened.append(conn)
                return conn

            with (
                mock.patch.dict(os.environ, {"CASELINKER_DB": str(db_path)}, clear=False),
                mock.patch.object(_MOD.sqlite3, "connect", side_effect=tracking_connect),
                mock.patch.object(_MOD, "read_live_identity", return_value={"case_count": 0}),
                mock.patch.object(_MOD, "rebuild_decision", return_value="current"),
                mock.patch.object(_MOD, "snapshot_freshness", return_value={"stale": False}),
            ):
                result = _MOD.refresh_platform_affordance_evidence(root)

            self.assertEqual(result["decision"], "current")
            self.assertFalse(result["rebuilt"])
            self.assertEqual(len(opened), 1)
            self.assertTrue(opened[0].closed)
            ro_conn = _MOD._connect_ro(db_path)
            try:
                with self.assertRaises(sqlite3.OperationalError):
                    ro_conn.execute("CREATE TABLE should_fail (x INT)")
            finally:
                ro_conn.close()


if __name__ == "__main__":
    unittest.main()
