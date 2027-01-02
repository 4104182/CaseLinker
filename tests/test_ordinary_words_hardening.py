"""Hardening tests for scripts/run/ordinary_words.py."""

from __future__ import annotations

import importlib.util
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run" / "ordinary_words.py"
_SPEC = importlib.util.spec_from_file_location("ordinary_words", _SCRIPT)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


class TestOrdinaryWordsHardening(unittest.TestCase):
    def test_missing_db_does_not_create_empty_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            missing = Path(td) / "missing.db"
            out = Path(td) / "ordinary_words.txt"
            with (
                mock.patch.object(_MOD, "OUT", out),
                mock.patch("sys.argv", ["ordinary_words.py", "--db", str(missing)]),
            ):
                with self.assertRaises(sqlite3.OperationalError):
                    _MOD.main()
            self.assertFalse(missing.exists())
            self.assertFalse(out.exists())

    def test_special_chars_path_and_non_dict_raw_data(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            special_dir = Path(td) / "db#hash?query"
            special_dir.mkdir()
            db_path = special_dir / "cases%1.db"
            out = Path(td) / "ordinary_words.txt"
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE cases (source TEXT, raw_data TEXT)")
            for i in range(6):
                src = f"S{i % 3}"
                conn.execute("INSERT INTO cases VALUES (?, ?)", (src, json.dumps({"case_text": "hello world"})))
            conn.execute("INSERT INTO cases VALUES (?, ?)", ("S0", json.dumps(["not-a-dict"])))
            conn.execute("INSERT INTO cases VALUES (?, ?)", ("S1", json.dumps(None)))
            conn.commit()
            conn.close()

            with (
                mock.patch.object(_MOD, "OUT", out),
                mock.patch("sys.argv", ["ordinary_words.py", "--db", str(db_path)]),
            ):
                _MOD.main()

            self.assertEqual(out.read_text(encoding="utf-8"), "hello\nworld\n")


if __name__ == "__main__":
    unittest.main()
