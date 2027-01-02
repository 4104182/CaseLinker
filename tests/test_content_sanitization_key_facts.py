"""Targeted tests for ContentSanitizer.extract_key_facts guards."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


def _load_module():
    path = Path(__file__).resolve().parents[1] / "src" / "processing" / "ml" / "content_sanitization.py"
    spec = importlib.util.spec_from_file_location("content_sanitization_key_facts_test", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["content_sanitization_key_facts_test"] = mod
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.modules.pop("content_sanitization_key_facts_test", None)
    return mod


class ExtractKeyFactsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()
        cls.sanitizer = cls.mod.ContentSanitizer(summarization_model=None)

    def test_valid_outcome_and_ages(self) -> None:
        case = {
            "id": "case-1",
            "prosecution_outcome": {"booking_status": "sentenced", "charges": ["a", "b"]},
            "case_demographics": {"ages": [12, 15], "age_range": {"min": 10, "max": 16}},
        }
        facts = self.sanitizer.extract_key_facts(case)
        self.assertEqual(facts["prosecution_outcome"], {"booking_status": "sentenced", "charge_count": 2})
        self.assertEqual(facts["victim_age_range"], {"min": 10, "max": 16})

    def test_none_prosecution_outcome_does_not_crash(self) -> None:
        facts = self.sanitizer.extract_key_facts({"id": "case-2", "prosecution_outcome": None})
        self.assertEqual(facts["prosecution_outcome"], {"booking_status": None, "charge_count": 0})

    def test_none_charges_does_not_crash(self) -> None:
        facts = self.sanitizer.extract_key_facts(
            {"id": "case-3", "prosecution_outcome": {"booking_status": "charged", "charges": None}}
        )
        self.assertEqual(facts["prosecution_outcome"], {"booking_status": "charged", "charge_count": 0})

    def test_non_dict_demographics_does_not_crash(self) -> None:
        facts = self.sanitizer.extract_key_facts({"id": "case-4", "case_demographics": "unknown"})
        self.assertNotIn("victim_age_range", facts)

    def test_bool_ages_are_excluded(self) -> None:
        case = {
            "id": "case-5",
            "case_demographics": {"ages": [True, False, 14], "age_range": {"min": False, "max": True}},
        }
        facts = self.sanitizer.extract_key_facts(case)
        self.assertEqual(facts["victim_age_range"], {"min": 14, "max": 14})


if __name__ == "__main__":
    unittest.main()
