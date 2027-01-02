"""Tests for read-only SQLite URI encoding and connection closing in backfill_case_fingerprints.py."""

from __future__ import annotations

import importlib.util
import sqlite3
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts" / "run" / "backfill_case_fingerprints.py"


def _load_module():
    pkg = types.ModuleType("caselinker")
    proc = types.ModuleType("caselinker.processing")
    batching = types.ModuleType("caselinker.processing.batching")
    batching.case_batching = lambda *a, **kw: []
    fp = types.ModuleType("caselinker.processing.case_fingerprint")
    fp.NORMALIZATION_VERSION = "fp-1"
    storage = types.ModuleType("caselinker.storage")
    fp_store = types.ModuleType("caselinker.storage.fingerprint_store")
    fp_store.report_fingerprints = lambda rows: {"cases": len(rows), "shared_sets": [], "unique_fingerprints": len(rows)}
    fp_store.source_file_from_raw = lambda raw: ""
    st_mod = types.ModuleType("caselinker.storage.storage")

    class _FakeStorage:
        def __init__(self, path):
            self.path = path

        def load_fingerprint_index(self):
            return types.SimpleNamespace(used=[], by_fingerprint={})

    st_mod.CaseStorage = _FakeStorage

    modules = {
        "caselinker": pkg,
        "caselinker.processing": proc,
        "caselinker.processing.batching": batching,
        "caselinker.processing.case_fingerprint": fp,
        "caselinker.storage": storage,
        "caselinker.storage.fingerprint_store": fp_store,
        "caselinker.storage.storage": st_mod,
    }
    with mock.patch.dict(sys.modules, modules):
        spec = importlib.util.spec_from_file_location("backfill_fp_mod", SCRIPT_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module


class TestBackfillFingerprintsSqlite(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_report_sqlite_uses_encoded_ro_uri(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "cases #1?q=2%3.db"
            conn = sqlite3.connect(str(db_path))
            conn.execute("CREATE TABLE cases (id TEXT, source TEXT, raw_data TEXT)")
            conn.commit()
            conn.close()

            seen_uris = []
            real_connect = sqlite3.connect

            def _spy_connect(dsn, *args, **kwargs):
                seen_uris.append((dsn, kwargs.get("uri")))
                return real_connect(dsn, *args, **kwargs)

            with mock.patch.object(self.mod.sqlite3, "connect", side_effect=_spy_connect):
                report = self.mod.report_sqlite(db_path)

            self.assertEqual(report["cases"], 0)
            self.assertEqual(seen_uris, [(f"{db_path.resolve().as_uri()}?mode=ro", True)])

    def test_report_sqlite_closes_connection_on_query_error(self):
        closed = []

        class _BrokenConn:
            def execute(self, *args, **kwargs):
                raise sqlite3.OperationalError("no such table: cases")

            def close(self):
                closed.append(True)

        with mock.patch.object(self.mod.sqlite3, "connect", return_value=_BrokenConn()):
            with self.assertRaises(sqlite3.OperationalError):
                self.mod.report_sqlite(Path("/tmp/unused.db"))

        self.assertEqual(closed, [True])

    def test_prove_resplit_closes_connection_on_query_error(self):
        closed = []

        class _BrokenConn:
            def execute(self, *args, **kwargs):
                raise sqlite3.OperationalError("boom")

            def close(self):
                closed.append(True)

        with mock.patch.object(self.mod.sqlite3, "connect", return_value=_BrokenConn()):
            with self.assertRaises(sqlite3.OperationalError):
                self.mod.prove_resplit(Path("/tmp/unused.db"))

        self.assertEqual(closed, [True])


if __name__ == "__main__":
    unittest.main()
