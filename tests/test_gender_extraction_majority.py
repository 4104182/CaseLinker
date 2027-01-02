"""Regression tests for _majority tie-breaking and age/text guards in gender_extraction."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "src" / "processing" / "gender_extraction.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("gender_extraction_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class GenderExtractionMajorityTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_majority_returns_none_for_any_tie(self):
        self.assertIsNone(self.mod._majority(["female", "male"]))
        self.assertIsNone(self.mod._majority(["female", "female", "male", "male"]))
        self.assertIsNone(self.mod._majority(["male", "female", "male", "female", "male", "female"]))

    def test_majority_returns_clear_winner(self):
        self.assertEqual(self.mod._majority(["female"]), "female")
        self.assertEqual(self.mod._majority(["female", "female", "male"]), "female")
        self.assertEqual(self.mod._majority(["female", "male", "male"]), "male")
        self.assertIsNone(self.mod._majority([]))

    def test_extract_victim_gender_tied_multi_votes_returns_none(self):
        pad = " " + ("Investigators reviewed records from the county archive. " * 2)
        text = (
            "A 14-year-old girl was contacted."
            + pad
            + "The 14-year-old female spoke to officers."
            + pad
            + "A 14-year-old boy was contacted."
            + pad
            + "The 14-year-old male spoke to officers."
        )
        self.assertIsNone(self.mod.extract_victim_gender(text, [14]))

    def test_extract_victim_gender_ignores_bool_ages_and_non_string_text(self):
        self.assertIsNone(self.mod.extract_victim_gender("A 1-year-old girl was harmed.", [True]))
        self.assertIsNone(self.mod.extract_victim_gender(12345, [14]))

    def test_extract_perpetrator_gender_non_string_text(self):
        self.assertIsNone(self.mod.extract_perpetrator_gender(12345, [35]))

    def test_extract_perpetrator_gender_tied_multi_votes_returns_none(self):
        text = (
            "Police arrested a 35-year-old man and charged a 35-year-old male. "
            "Police arrested a 35-year-old woman and charged a 35-year-old female."
        )
        self.assertIsNone(self.mod.extract_perpetrator_gender(text, [35]))


if __name__ == "__main__":
    unittest.main()
