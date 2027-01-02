"""Verify scripts/verify/extraction/*.py use encoded read-only SQLite URIs and close connections."""

from __future__ import annotations

import importlib.util
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_REPO_ROOT = Path(__file__).resolve().parents[1]
_EXT_DIR = _REPO_ROOT / "scripts" / "verify" / "extraction"
_SCRIPTS = (
    "freeze_agency_holdout.py",
    "freeze_agency_sample.py",
    "freeze_grounding_holdouts.py",
    "freeze_location_holdout.py",
    "freeze_location_sample.py",
    "measure_agency_precision.py",
)


class _TrackingConn:
    def __init__(self, inner: sqlite3.Connection) -> None:
        object.__setattr__(self, "_inner", inner)
        object.__setattr__(self, "closed", False)

    def close(self) -> None:
        object.__setattr__(self, "closed", True)
        self._inner.close()

    def __setattr__(self, name: str, value: object) -> None:
        setattr(self._inner, name, value)

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


class TestExtractionVerifySqliteUriAndClose(unittest.TestCase):
    def test_no_raw_file_uri_interpolation_in_extraction_scripts(self) -> None:
        for name in _SCRIPTS:
            text = (_EXT_DIR / name).read_text(encoding="utf-8")
            with self.subTest(script=name):
                self.assertNotIn('f"file:{', text)
                self.assertIn(".resolve().as_uri()", text)
                self.assertIn("closing(", text)

    def test_measure_agency_precision_closes_conn_on_error_and_encodes_uri(self) -> None:
        spec = importlib.util.spec_from_file_location("measure_agency_precision", _EXT_DIR / "measure_agency_precision.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as td:
            special_root = Path(td) / "repo#hash?q=1"
            special_root.mkdir()
            db_path = special_root / "caselinker.db"
            raw = sqlite3.connect(db_path)
            raw.execute("CREATE TABLE cases (id TEXT, source TEXT, extracted_features TEXT)")
            raw.execute("INSERT INTO cases VALUES (?, ?, ?)", ("c1", "TEST", '{"agencies_involved": ["Test PD"]}'))
            raw.commit()
            raw.close()

            opened: list[_TrackingConn] = []
            real_connect = sqlite3.connect

            def tracking_connect(*args, **kwargs):
                c = _TrackingConn(real_connect(*args, **kwargs))
                opened.append(c)
                return c

            class _ExplodingAG:
                @staticmethod
                def ground_case_agencies(*_args, **_kwargs):
                    raise RuntimeError("boom")

            with (
                mock.patch.object(mod, "ROOT", special_root),
                mock.patch.object(mod.sqlite3, "connect", side_effect=tracking_connect),
            ):
                with self.assertRaises(RuntimeError):
                    mod.corpus_status_counts(_ExplodingAG())

            self.assertEqual(len(opened), 1)
            self.assertTrue(opened[0].closed)


if __name__ == "__main__":
    unittest.main()
