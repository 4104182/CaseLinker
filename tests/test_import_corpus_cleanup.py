"""Tests for connection closing and cleanup on failure in import_corpus_from_api.py."""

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
SCRIPT_PATH = REPO_ROOT / "scripts" / "run" / "import_corpus_from_api.py"


def _load_module():
    st_mod = types.ModuleType("caselinker.storage.storage")

    class _FakeStorage:
        def __init__(self, path):
            Path(path).write_bytes(b"")

    st_mod.CaseStorage = _FakeStorage
    mods = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.storage": types.ModuleType("caselinker.storage"),
        "caselinker.storage.storage": st_mod,
    }
    with mock.patch.dict(sys.modules, mods):
        spec = importlib.util.spec_from_file_location("import_corpus_from_api_mod", SCRIPT_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module


class TestImportCorpusCleanup(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_load_corpus_closes_and_unlinks_when_table_probe_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "corpus.db"
            closed = []
            rolled_back = []

            class _BrokenConn:
                def execute(self, *args, **kwargs):
                    raise sqlite3.DatabaseError("file is not a database")

                def rollback(self):
                    rolled_back.append(True)

                def close(self):
                    closed.append(True)

            with mock.patch.object(self.mod.sqlite3, "connect", return_value=_BrokenConn()):
                with self.assertRaises(sqlite3.DatabaseError):
                    self.mod.load_corpus([], db_path)

            self.assertEqual(closed, [True])
            self.assertEqual(rolled_back, [True])
            self.assertFalse(db_path.exists())


if __name__ == "__main__":
    unittest.main()
