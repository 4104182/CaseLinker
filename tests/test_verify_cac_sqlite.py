"""Tests for read-only SQLite URI handling in scripts/verify/verify_cac.py."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sqlite3
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts" / "verify" / "verify_cac.py"


def _load_module():
    sources = types.ModuleType("caselinker.sources")
    sources.detect_source = lambda *a, **kw: ""
    mods = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.sources": sources,
    }
    with mock.patch.dict(sys.modules, mods):
        spec = importlib.util.spec_from_file_location("verify_cac_mod", SCRIPT_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module


class TestVerifyCacSqlite(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_main_opens_db_read_only_with_encoded_uri(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "cases #1?x=2%3.db"
            c = sqlite3.connect(str(db_path))
            c.execute("CREATE TABLE cases (id TEXT, source TEXT, raw_data TEXT, extracted_features TEXT)")
            c.commit()
            c.close()

            seen = []
            real_connect = sqlite3.connect

            def _spy_connect(dsn, *args, **kwargs):
                seen.append((dsn, kwargs.get("uri")))
                return real_connect(dsn, *args, **kwargs)

            def _check_ro(conn):
                with self.assertRaises(sqlite3.OperationalError):
                    conn.execute("CREATE TABLE should_fail (x INT)")
                return []

            with mock.patch.object(self.mod.sqlite3, "connect", side_effect=_spy_connect):
                with mock.patch.object(self.mod, "load_cases", side_effect=_check_ro):
                    with contextlib.redirect_stdout(io.StringIO()):
                        with mock.patch.object(sys, "argv", ["verify_cac.py", "--db", str(db_path), "--quiet"]):
                            rc = self.mod.main()

            self.assertEqual(rc, 0)
            self.assertEqual(seen, [(f"{db_path.resolve().as_uri()}?mode=ro", True)])


if __name__ == "__main__":
    unittest.main()
