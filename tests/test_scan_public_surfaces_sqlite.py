"""Tests for read-only SQLite URI encoding and connection closing in scan_public_surfaces_for_names.py."""

from __future__ import annotations

import importlib.util
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts" / "verify" / "scan_public_surfaces_for_names.py"


def _load_module():
    import types
    mods = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.processing": types.ModuleType("caselinker.processing"),
        "caselinker.processing.field_assertions": types.ModuleType("caselinker.processing.field_assertions"),
        "caselinker.processing.field_assertions.people_mask": types.ModuleType("caselinker.processing.field_assertions.people_mask"),
    }
    with mock.patch.dict(sys.modules, mods):
        spec = importlib.util.spec_from_file_location("scan_public_surfaces_mod", SCRIPT_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module


class TestScanPublicSurfacesSqlite(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_main_uses_encoded_ro_uri_and_closes_on_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "cases #1?x=2%3.db"
            c = sqlite3.connect(str(db_path))
            c.execute("CREATE TABLE cases (id TEXT, source TEXT, raw_data TEXT, extracted_features TEXT)")
            c.commit()
            c.close()

            seen = []
            closed = []
            real_connect = sqlite3.connect

            class _TrackedConn:
                def __init__(self, conn):
                    self._conn = conn

                def close(self):
                    closed.append(True)
                    self._conn.close()

                def __getattr__(self, name):
                    return getattr(self._conn, name)

            def _spy_connect(dsn, *args, **kwargs):
                seen.append((dsn, kwargs.get("uri")))
                return _TrackedConn(real_connect(dsn, *args, **kwargs))

            with mock.patch.object(self.mod.sqlite3, "connect", side_effect=_spy_connect):
                with mock.patch.object(self.mod, "case_people", side_effect=RuntimeError("boom")):
                    with mock.patch.object(
                        sys,
                        "argv",
                        ["scan_public_surfaces_for_names.py", "--sqlite", str(db_path), "--no-api"],
                    ):
                        with self.assertRaises(RuntimeError):
                            self.mod.main()

            self.assertEqual(seen, [(f"{db_path.resolve().as_uri()}?mode=ro", True)])
            self.assertEqual(closed, [True])


if __name__ == "__main__":
    unittest.main()
