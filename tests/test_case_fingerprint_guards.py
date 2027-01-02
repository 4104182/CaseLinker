"""Regression tests for non-string input guards in case_fingerprint."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "src" / "processing" / "case_fingerprint.py"


def _load_module():
    stub_pkg = types.ModuleType("caselinker")
    stub_proc = types.ModuleType("caselinker.processing")
    stub_batching = types.ModuleType("caselinker.processing.batching")

    def _clean_artifacts_from_text(text):
        return text.replace("\r\n", "\n").strip()

    stub_batching.clean_artifacts_from_text = _clean_artifacts_from_text
    prev = {
        name: sys.modules.get(name)
        for name in (
            "caselinker",
            "caselinker.processing",
            "caselinker.processing.batching",
        )
    }
    sys.modules["caselinker"] = stub_pkg
    sys.modules["caselinker.processing"] = stub_proc
    sys.modules["caselinker.processing.batching"] = stub_batching
    try:
        spec = importlib.util.spec_from_file_location("case_fingerprint_under_test", MODULE_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(module)
        return module
    finally:
        for name, value in prev.items():
            if value is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = value


def _with_stub_batching(fn):
    stub_pkg = types.ModuleType("caselinker")
    stub_proc = types.ModuleType("caselinker.processing")
    stub_batching = types.ModuleType("caselinker.processing.batching")
    stub_batching.clean_artifacts_from_text = lambda text: text.replace("\r\n", "\n").strip()
    prev = {
        name: sys.modules.get(name)
        for name in (
            "caselinker",
            "caselinker.processing",
            "caselinker.processing.batching",
        )
    }
    sys.modules["caselinker"] = stub_pkg
    sys.modules["caselinker.processing"] = stub_proc
    sys.modules["caselinker.processing.batching"] = stub_batching
    try:
        return fn()
    finally:
        for name, value in prev.items():
            if value is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = value


class CaseFingerprintGuardsTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_normalize_case_text_valid_string(self):
        result = _with_stub_batching(lambda: self.mod.normalize_case_text("  Newsroom, Hello\u2019s \u2014 World!  "))
        self.assertEqual(result, "hello's - world!")

    def test_normalize_case_text_non_string_returns_empty(self):
        for bad in (123, 4.5, ["text"], {"a": 1}, True):
            with self.subTest(bad=bad):
                self.assertEqual(_with_stub_batching(lambda b=bad: self.mod.normalize_case_text(b)), "")

    def test_normalize_case_text_none_and_empty(self):
        self.assertEqual(_with_stub_batching(lambda: self.mod.normalize_case_text("")), "")
        self.assertEqual(_with_stub_batching(lambda: self.mod.normalize_case_text(None)), "")

    def test_next_free_valid_provisional_id(self):
        idx = self.mod.FingerprintIndex()
        idx.note_existing_id("idaho_2025_001")
        self.assertEqual(idx.next_free("idaho_2025_001"), "idaho_2025_002")

    def test_next_free_non_string_provisional_id_falls_back_to_case_prefix(self):
        idx = self.mod.FingerprintIndex()
        for bad in (123, ["idaho_2025_001"], {"id": "x"}, True, None, ""):
            with self.subTest(bad=bad):
                self.assertEqual(idx.next_free(bad), "case_001")

    def test_assign_content_locked_ids_non_string_case_text(self):
        idx = self.mod.FingerprintIndex()
        kept, duplicates = _with_stub_batching(
            lambda: self.mod.assign_content_locked_ids(
                [{"case_id": "org_2026_001", "case_text": 12345, "source_file": "a.pdf"}],
                idx,
            )
        )
        self.assertEqual(len(kept), 1)
        self.assertEqual(duplicates, [])
        self.assertEqual(kept[0]["case_id"], "org_2026_001")

    def test_assign_content_locked_ids_deduplicates_matching_strings(self):
        idx = self.mod.FingerprintIndex()
        kept, duplicates = _with_stub_batching(
            lambda: self.mod.assign_content_locked_ids(
                [
                    {"case_id": "org_2026_001", "case_text": "Same Story", "source_file": "a.pdf"},
                    {"case_id": "org_2026_002", "case_text": "same  story", "source_file": "b.pdf"},
                ],
                idx,
            )
        )
        self.assertEqual(len(kept), 1)
        self.assertEqual(len(duplicates), 1)
        self.assertEqual(duplicates[0]["duplicate_of_case_id"], kept[0]["case_id"])


if __name__ == "__main__":
    unittest.main()
