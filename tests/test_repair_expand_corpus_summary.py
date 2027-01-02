"""Tests that _corpus_summary closes its SQLite connection if assertion_store import fails."""

from __future__ import annotations

import builtins
import importlib.util
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "caselinker_mcp" / "repair_expand.py"


def _load_repair_expand():
    spec = importlib.util.spec_from_file_location("repair_expand_mod_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class _TrackingConn:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class TestRepairExpandCorpusSummary(unittest.TestCase):
    def setUp(self):
        self.mod = _load_repair_expand()

    def test_closes_connection_when_assertion_store_import_fails(self):
        conn = _TrackingConn()
        real_import = builtins.__import__

        def _failing_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "caselinker.storage.assertion_store":
                raise ImportError("boom")
            return real_import(name, globals, locals, fromlist, level)

        with mock.patch.object(self.mod, "_connect", return_value=conn), \
             mock.patch.dict(sys.modules, {"caselinker.storage.assertion_store": None}), \
             mock.patch.object(builtins, "__import__", side_effect=_failing_import):
            with self.assertRaises(ImportError):
                self.mod._corpus_summary()

        self.assertTrue(conn.closed, "SQLite connection leaked when assertion_store import failed")

    def test_missing_database_returns_unavailable(self):
        with mock.patch.object(self.mod, "_connect", side_effect=FileNotFoundError("no db")):
            result = self.mod._corpus_summary()
        self.assertEqual(result, {"available": False, "reason": "no db"})


if __name__ == "__main__":
    unittest.main()
