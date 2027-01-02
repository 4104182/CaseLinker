"""Tests for non-dict JSON guards in src/storage/document_store.py."""

from __future__ import annotations

import importlib.util
import sqlite3
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "src" / "storage" / "document_store.py"


def _load_module():
    terms = types.ModuleType("caselinker.processing.terms")
    terms.WORDINGS = ("csam", "cp")
    terms.wording = lambda text: {}
    dk = types.ModuleType("caselinker.processing.document_kinds")
    dk.PRESS_RELEASE = "press"
    mods = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.processing": types.ModuleType("caselinker.processing"),
        "caselinker.processing.terms": terms,
        "caselinker.processing.document_kinds": dk,
        "caselinker.storage": types.ModuleType("caselinker.storage"),
        "caselinker.storage.case_storage_utils": types.SimpleNamespace(merge_extracted_feature_fields=lambda a, b: a),
    }
    with mock.patch.dict(sys.modules, mods):
        spec = importlib.util.spec_from_file_location("document_store_mod", MODULE_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module


class TestDocumentStoreJsonGuards(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_count_filing_wording_ignores_non_dict_features_and_wording(self):
        conn = sqlite3.connect(":memory:")
        try:
            conn.execute("CREATE TABLE document_cases (extracted_features TEXT)")
            conn.execute("CREATE TABLE document_filings (id TEXT)")
            conn.executemany(
                "INSERT INTO document_cases (extracted_features) VALUES (?)",
                [
                    ('["not-a-dict"]',),
                    ('{"wording": ["not-a-dict"]}',),
                    ('{"wording": {"csam": {"filings": 2, "mentions": 5}, "unknown": {"filings": 1, "mentions": 1}}}',),
                ],
            )
            conn.execute("INSERT INTO document_filings (id) VALUES ('f1')")
            result = self.mod.count_filing_wording(conn.cursor())
            self.assertEqual(result["documents"], 1)
            self.assertEqual(result["wording"]["csam"], {"documents": 2, "mentions": 5})
        finally:
            conn.close()

    def test_iter_releases_handles_non_dict_raw_data(self):
        conn = sqlite3.connect(":memory:")
        try:
            conn.execute("CREATE TABLE cases (id TEXT, source_url TEXT, extracted_features TEXT, raw_data TEXT)")
            conn.execute(
                "INSERT INTO cases VALUES (?, ?, ?, ?)",
                ("c1", "https://example.com/1", "[]", '["not-a-dict"]'),
            )
            rows = list(self.mod.iter_releases(conn.cursor(), "sqlite"))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0][0], "c1")
            self.assertEqual(rows[0][2], {})
            self.assertEqual(rows[0][3], "")
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
