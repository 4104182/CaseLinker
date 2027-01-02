"""Tests for read-only SQLite URI handling in scripts/verify/paper/verify_paper.py."""

from __future__ import annotations

import importlib.util
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "verify" / "paper" / "verify_paper.py"
_SPEC = importlib.util.spec_from_file_location("verify_paper", _SCRIPT)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


class TestVerifyPaperRoSqlite(unittest.TestCase):
    def test_snapshot_missing_db_does_not_create_empty_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            missing = Path(td) / "missing.db"
            out_dir = Path(td) / "out"
            out_dir.mkdir()
            snap = out_dir / "snap.json"

            with (
                mock.patch.object(_MOD, "load_or_build_paper_text", return_value=("", None)),
                mock.patch.object(_MOD, "build_claims", return_value=[]),
                mock.patch.object(_MOD, "build_context", return_value=object()),
                mock.patch.object(_MOD, "verify_all", return_value=[]),
                mock.patch.object(_MOD, "write_reports", return_value=(out_dir / "c.md", out_dir / "t.md")),
                mock.patch.object(_MOD, "git_code_revision", return_value="deadbeef"),
            ):
                with self.assertRaises(sqlite3.OperationalError):
                    _MOD.main(["--db", str(missing), "--out", str(out_dir), "--snapshot", str(snap)])

            self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
