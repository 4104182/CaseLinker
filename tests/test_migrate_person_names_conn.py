"""Tests for read-only dry-run SQLite URI and connection closing in migrate_person_names.py."""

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
SCRIPT_PATH = REPO_ROOT / "scripts" / "run" / "migrate_person_names.py"


def _load_module():
    pm = types.ModuleType("caselinker.processing.field_assertions.people_mask")
    pm.NAME_KEYS = ("entity",)
    res = types.ModuleType("caselinker.processing.field_assertions.resolution")
    mods = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.processing": types.ModuleType("caselinker.processing"),
        "caselinker.processing.field_assertions": types.ModuleType("caselinker.processing.field_assertions"),
        "caselinker.processing.field_assertions.people_mask": pm,
        "caselinker.processing.field_assertions.resolution": res,
    }
    with mock.patch.dict(sys.modules, mods):
        spec = importlib.util.spec_from_file_location("migrate_person_names_mod", SCRIPT_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module


class TestMigratePersonNamesConn(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_dry_run_opens_sqlite_read_only_and_closes(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "cases #1?x=2%3.db"
            c = sqlite3.connect(str(db_path))
            c.execute("CREATE TABLE field_assertions (id TEXT, extras_json TEXT)")
            c.execute("CREATE TABLE field_resolutions (id TEXT, final_json TEXT)")
            c.execute("CREATE TABLE cases (id TEXT, extracted_features TEXT, raw_data TEXT, updated_at TEXT)")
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
                with mock.patch.object(self.mod, "migrate_features", return_value=([], {})):
                    with mock.patch.object(self.mod, "migrate_assertions", return_value=([], 0)):
                        with mock.patch.object(self.mod, "migrate_resolutions", return_value=[]):
                            with mock.patch.object(
                                sys,
                                "argv",
                                ["migrate_person_names.py", "--sqlite", str(db_path)],
                            ):
                                with contextlib.redirect_stdout(io.StringIO()):
                                    self.mod.main()

            self.assertEqual(seen, [(f"{db_path.resolve().as_uri()}?mode=ro", True)])
            self.assertEqual(closed, [True])


if __name__ == "__main__":
    unittest.main()
