"""Tests for connection closing and non-dict raw_data handling in backfill_stored_locations.py."""

from __future__ import annotations

import importlib.util
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts" / "run" / "backfill_stored_locations.py"


def _load_module():
    import sys, types
    ner = types.ModuleType("caselinker.processing.ml.ner_extraction")
    ner.stored_location = lambda value: value
    mods = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.processing": types.ModuleType("caselinker.processing"),
        "caselinker.processing.ml": types.ModuleType("caselinker.processing.ml"),
        "caselinker.processing.ml.ner_extraction": ner,
    }
    with mock.patch.dict(sys.modules, mods):
        spec = importlib.util.spec_from_file_location("backfill_stored_locations_mod", SCRIPT_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module


class TestBackfillStoredLocationsHardening(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_apply_backfill_closes_connection_on_query_error(self):
        closed = []

        class _BrokenConn:
            row_factory = None

            def execute(self, *args, **kwargs):
                raise sqlite3.OperationalError("no such table: cases")

            def close(self):
                closed.append(True)

        with mock.patch.object(self.mod.sqlite3, "connect", return_value=_BrokenConn()):
            with self.assertRaises(sqlite3.OperationalError):
                self.mod.apply_backfill(Path("/tmp/unused.db"))

        self.assertEqual(closed, [True])

    def test_apply_backfill_handles_non_dict_raw_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "cases.db"
            conn = sqlite3.connect(str(db_path))
            conn.execute("CREATE TABLE cases (id TEXT, raw_data TEXT, extracted_features TEXT, updated_at TEXT)")
            conn.execute(
                "INSERT INTO cases (id, raw_data, extracted_features, updated_at) VALUES (?, ?, ?, ?)",
                ("c1", '["not-a-dict"]', '{"locations": ["Austin, TX"]}', "2026-01-01"),
            )
            conn.commit()
            conn.close()

            with mock.patch.object(self.mod, "rederive_locations", side_effect=lambda text, locs: locs):
                report = self.mod.apply_backfill(db_path)

            self.assertIsInstance(report, dict)


if __name__ == "__main__":
    unittest.main()
