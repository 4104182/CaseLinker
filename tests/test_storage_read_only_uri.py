"""Tests that CaseStorage.read_only and _file_of properly handle encoded file: URIs."""

from __future__ import annotations

import importlib.util
import sqlite3
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

_REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_storage():
    base = types.ModuleType("caselinker.storage.case_storage_base")
    base.CaseStorageBase = object
    base.Dialect = lambda **kw: types.SimpleNamespace(**kw)
    prov = types.ModuleType("caselinker.storage.provenance")
    prov.apply_sqlite_provenance_schema = lambda *a, **kw: None
    stubs = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.storage": types.ModuleType("caselinker.storage"),
        "caselinker.storage.case_storage_base": base,
        "caselinker.storage.provenance": prov,
    }
    spec = importlib.util.spec_from_file_location(
        "caselinker_storage_mod", _REPO_ROOT / "src" / "storage" / "storage.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


storage = _load_storage()


class TestStorageReadOnlyUri(unittest.TestCase):
    def test_read_only_handles_special_chars_and_stays_ro(self) -> None:
        for name in ("cases#frag.db", "cases?mode=rw.db", "cases%20name.db", "cases space.db"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                db = Path(tmp) / name
                writer = sqlite3.connect(db)
                writer.execute("CREATE TABLE cases (id TEXT)")
                writer.execute("INSERT INTO cases VALUES ('ok')")
                writer.commit()
                writer.close()

                ro = storage.CaseStorage.read_only(str(db))
                self.assertFalse(ro._database_missing(), f"_database_missing() wrong for {ro.db_path}")
                with ro._connection() as conn:
                    rows = conn.execute("SELECT id FROM cases").fetchall()
                    self.assertEqual(rows, [("ok",)])
                    with self.assertRaises(sqlite3.OperationalError):
                        conn.execute("CREATE TABLE should_fail (x INT)")
                self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), [name])


if __name__ == "__main__":
    unittest.main()
