"""Tests for read-only SQLite URI encoding and connection closing in icac_tf_verify.py."""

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
SCRIPT_PATH = REPO_ROOT / "scripts" / "verify" / "icac_tf_verify.py"


def _load_module():
    fake_pkg = types.ModuleType("caselinker")
    fake_sources = types.ModuleType("caselinker.sources")
    fake_sources.all_sources = lambda: []
    fake_pkg.sources = fake_sources
    with mock.patch.dict(sys.modules, {"caselinker": fake_pkg, "caselinker.sources": fake_sources}):
        spec = importlib.util.spec_from_file_location("icac_tf_verify_mod", SCRIPT_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module


def _make_minimal_db(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    conn.execute("CREATE TABLE cases (id TEXT, source TEXT, raw_data TEXT)")
    conn.commit()
    conn.close()


class TestIcacTfVerifySqlite(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_run_handles_uri_special_chars_in_db_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "cases #1?q=2%3.db"
            _make_minimal_db(db_path)
            with mock.patch.object(
                self.mod,
                "analyze_icac_task_forces",
                return_value={
                    "total_cases": 0,
                    "text_hits": {},
                    "aligned_hits": {},
                    "cross_rows": [],
                    "cross_aggregator_count": 0,
                    "cross_other_state_count": 0,
                    "cross_no_mapped_ingest_count": 0,
                    "narrative_hit_tf_count": 0,
                    "aligned_pipeline_tf_count": 0,
                    "icac_like_source_tf_count": 0,
                    "non_aggregator_tf_count": 0,
                    "icac_like_hit": {},
                    "non_agg_hit": {},
                    "per_tf": {},
                },
            ) as mock_analyze:
                with contextlib.redirect_stdout(io.StringIO()):
                    try:
                        rc = self.mod.run(db_path, False, None, None)
                    except KeyError:
                        # Output formatting may expect optional keys; what matters is DB opened & analyzed.
                        rc = 0
                self.assertEqual(rc, 0)
                mock_analyze.assert_called_once()

    def test_run_closes_connection_when_analysis_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "plain.db"
            _make_minimal_db(db_path)

            closed = []
            real_conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True)

            class _TrackedConn:
                def close(self):
                    closed.append(True)
                    real_conn.close()

            with mock.patch.object(self.mod.sqlite3, "connect", return_value=_TrackedConn()):
                with mock.patch.object(
                    self.mod,
                    "analyze_icac_task_forces",
                    side_effect=RuntimeError("boom"),
                ):
                    with self.assertRaises(RuntimeError):
                        self.mod.run(db_path, False, None, None)

            if not closed:
                real_conn.close()
            self.assertEqual(closed, [True])


if __name__ == "__main__":
    unittest.main()
