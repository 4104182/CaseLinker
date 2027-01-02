"""Regression tests for non-string input guards in processing.terms."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "src" / "processing" / "terms.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("terms_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class TermsGuardsTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_csam_replaces_expected_phrases(self):
        self.assertEqual(
            self.mod.csam("Charged with possession of child pornography and child porn."),
            "Charged with possession of CSAM and CSAM.",
        )

    def test_csam_handles_none_and_non_string_inputs(self):
        for bad in (None, 123, ["child porn"], {"text": "x"}, True):
            with self.subTest(bad=bad):
                self.assertEqual(self.mod.csam(bad), "")

    def test_wording_counts_matching_terms(self):
        counts = self.mod.wording("The filing refers to child pornography and CSAM.")
        self.assertEqual(counts, {"child_pornography": 1, "csam": 1})

    def test_wording_handles_none_and_non_string_inputs(self):
        for bad in (None, "", 123, ["CSAM"], {"text": "CSAM"}, True):
            with self.subTest(bad=bad):
                self.assertEqual(self.mod.wording(bad), {})


if __name__ == "__main__":
    unittest.main()
