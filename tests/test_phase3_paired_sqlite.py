"""Tests for read-only SQLite URI encoding and connection closing in phase3_paired_results.py."""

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
SCRIPT_PATH = REPO_ROOT / "scripts" / "verify" / "phase_3" / "phase3_paired_results.py"


def _load_module():
    fake_pg = types.ModuleType("psycopg2")
    fake_pg_extras = types.ModuleType("psycopg2.extras")
    fake_pg.extras = fake_pg_extras
    with mock.patch.dict(sys.modules, {"psycopg2": fake_pg, "psycopg2.extras": fake_pg_extras}):
        spec = importlib.util.spec_from_file_location("phase3_paired_mod", SCRIPT_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module


class TestPhase3PairedSqlite(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_main_uses_encoded_ro_uris_and_closes_on_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            baseline_path = Path(tmp) / "base #1?x=2%3.db"
            phase3_path = Path(tmp) / "p3 #1?x=2%3.db"
            for p in (baseline_path, phase3_path):
                c = sqlite3.connect(str(p))
                c.execute("CREATE TABLE cases (id TEXT, source TEXT, raw_data TEXT, extracted_features TEXT)")
                c.commit()
                c.close()

            seen = []
            closed = []
            real_connect = sqlite3.connect

            class _TrackedConn:
                def __init__(self, dsn, conn):
                    self._dsn = dsn
                    self._conn = conn

                def close(self):
                    closed.append(self._dsn)
                    self._conn.close()

                def __getattr__(self, name):
                    return getattr(self._conn, name)

            def _spy_connect(dsn, *args, **kwargs):
                seen.append((dsn, kwargs.get("uri")))
                return _TrackedConn(dsn, real_connect(dsn, *args, **kwargs))

            with mock.patch.object(self.mod, "BASELINE", baseline_path):
                with mock.patch.object(self.mod.sqlite3, "connect", side_effect=_spy_connect):
                    with mock.patch.object(self.mod, "_paired_sqlite", side_effect=RuntimeError("boom")):
                        with mock.patch.object(
                            sys,
                            "argv",
                            ["phase3_paired_results.py", "--phase3-sqlite", str(phase3_path)],
                        ):
                            with self.assertRaises(RuntimeError):
                                self.mod.main()

            expected_base = f"{baseline_path.resolve().as_uri()}?mode=ro"
            expected_p3 = f"{phase3_path.resolve().as_uri()}?mode=ro"
            self.assertEqual(seen, [(expected_base, True), (expected_p3, True)])
            self.assertEqual(set(closed), {expected_base, expected_p3})


if __name__ == "__main__":
    unittest.main()
