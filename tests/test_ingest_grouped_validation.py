"""Validation tests for scripts/run/ingest_grouped.py group-size handling."""

from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts" / "run" / "ingest_grouped.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("ingest_grouped_mod", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _fake_document_kinds():
    pkg = types.ModuleType("caselinker")
    proc = types.ModuleType("caselinker.processing")
    dk = types.ModuleType("caselinker.processing.document_kinds")
    dk.PRESS_RELEASE = "press"
    dk.kind_of_pdf = lambda path: "press"
    return {
        "caselinker": pkg,
        "caselinker.processing": proc,
        "caselinker.processing.document_kinds": dk,
    }


class TestIngestGroupedValidation(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_groups_rejects_zero_size(self):
        with mock.patch.dict(sys.modules, _fake_document_kinds()):
            with self.assertRaises(ValueError):
                self.mod._groups(["/tmp/a.pdf", "/tmp/b.pdf"], 0)

    def test_groups_rejects_negative_size(self):
        with mock.patch.dict(sys.modules, _fake_document_kinds()):
            with self.assertRaises(ValueError):
                self.mod._groups(["/tmp/a.pdf", "/tmp/b.pdf"], -2)

    def test_groups_rejects_bool_size(self):
        with mock.patch.dict(sys.modules, _fake_document_kinds()):
            with self.assertRaises(ValueError):
                self.mod._groups(["/tmp/a.pdf", "/tmp/b.pdf"], True)

    def test_groups_splits_valid_positive_size(self):
        with mock.patch.dict(sys.modules, _fake_document_kinds()):
            result = self.mod._groups(["/tmp/a.pdf", "/tmp/b.pdf", "/tmp/c.pdf"], 2)
        self.assertEqual(result, [["/tmp/a.pdf", "/tmp/b.pdf"], ["/tmp/c.pdf"]])

    def test_main_falls_back_on_invalid_env_group_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            list_file = Path(tmp) / "pdfs.txt"
            list_file.write_text("", encoding="utf-8")
            with mock.patch.dict(os.environ, {"INGEST_GROUP_SIZE": "not-an-int"}):
                with mock.patch.object(sys, "argv", ["ingest_grouped.py", "--list", str(list_file)]):
                    rc = self.mod.main()
            # Empty PDF list should return 1 cleanly instead of crashing with ValueError in argparse.
            self.assertEqual(rc, 1)

    def test_main_falls_back_on_empty_env_group_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            list_file = Path(tmp) / "pdfs.txt"
            list_file.write_text("", encoding="utf-8")
            with mock.patch.dict(os.environ, {"INGEST_GROUP_SIZE": ""}):
                with mock.patch.object(sys, "argv", ["ingest_grouped.py", "--list", str(list_file)]):
                    rc = self.mod.main()
            self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
