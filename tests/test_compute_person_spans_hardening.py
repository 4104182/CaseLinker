"""Tests for read-only SQLite URI, connection closing, and CLI bounds in compute_person_spans.py."""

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
SCRIPT_PATH = REPO_ROOT / "scripts" / "run" / "compute_person_spans.py"


def _load_module():
    pm = types.ModuleType("caselinker.processing.field_assertions.people_mask")
    pm.person_spans = lambda text, ner: ner
    mods = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.processing": types.ModuleType("caselinker.processing"),
        "caselinker.processing.field_assertions": types.ModuleType("caselinker.processing.field_assertions"),
        "caselinker.processing.field_assertions.people_mask": pm,
    }
    with mock.patch.dict(sys.modules, mods):
        spec = importlib.util.spec_from_file_location("compute_person_spans_mod", SCRIPT_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        return module


def _fake_stanza():
    st = types.ModuleType("stanza")

    class _Pipeline:
        def __init__(self, *a, **kw):
            pass

        def bulk_process(self, docs):
            return [types.SimpleNamespace(ents=[]) for _ in docs]

    class _Document:
        def __init__(self, *a, **kw):
            pass

    st.Pipeline = _Pipeline
    st.Document = _Document
    return {"stanza": st}


class TestComputePersonSpansHardening(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_main_rejects_nonpositive_batch(self):
        with mock.patch.dict(sys.modules, _fake_stanza()):
            with mock.patch.object(
                sys,
                "argv",
                ["compute_person_spans.py", "--sqlite", "x.db", "--out", "o.jsonl", "--batch", "0"],
            ):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as ctx:
                        self.mod.main()
        self.assertEqual(ctx.exception.code, 2)

    def test_main_rejects_negative_limit(self):
        with mock.patch.dict(sys.modules, _fake_stanza()):
            with mock.patch.object(
                sys,
                "argv",
                ["compute_person_spans.py", "--sqlite", "x.db", "--out", "o.jsonl", "--limit", "-1"],
            ):
                with contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as ctx:
                        self.mod.main()
        self.assertEqual(ctx.exception.code, 2)

    def test_main_uses_encoded_ro_uri_and_closes_db(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "cases #1?x=2%3.db"
            out_path = Path(tmp) / "out.jsonl"
            c = sqlite3.connect(str(db_path))
            c.execute("CREATE TABLE cases (id TEXT, raw_data TEXT, extracted_features TEXT)")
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

            with mock.patch.dict(sys.modules, _fake_stanza()):
                with mock.patch.object(self.mod.sqlite3, "connect", side_effect=_spy_connect):
                    with mock.patch.object(
                        sys,
                        "argv",
                        ["compute_person_spans.py", "--sqlite", str(db_path), "--out", str(out_path)],
                    ):
                        with contextlib.redirect_stdout(io.StringIO()):
                            self.mod.main()

            self.assertEqual(seen, [(f"{db_path.resolve().as_uri()}?mode=ro", True)])
            self.assertEqual(closed, [True])


if __name__ == "__main__":
    unittest.main()
