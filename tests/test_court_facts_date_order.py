"""Tests that read_offense_dates rejects inverted full dates in the same month."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "src" / "processing" / "court" / "facts.py"


def _load_facts():
    spec = importlib.util.spec_from_file_location("court_facts_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _filing(text: str):
    return {
        "doc_type": "indictment",
        "filing_id": "f1",
        "pages": [{"page": 1, "text": text}],
    }


class TestCourtFactsDateOrder(unittest.TestCase):
    def setUp(self):
        self.mod = _load_facts()

    def test_rejects_inverted_same_month_full_dates(self):
        text = (
            "COUNT 1\n"
            "Between May 11, 2024 and May 3, 2024, in the Western District of Texas, "
            "the defendant did knowingly possess contraband."
        )
        facts = self.mod.read_offense_dates(_filing(text))
        self.assertEqual(facts, [])

    def test_keeps_valid_same_month_full_dates(self):
        text = (
            "COUNT 1\n"
            "Between May 3, 2024 and May 11, 2024, in the Western District of Texas, "
            "the defendant did knowingly possess contraband."
        )
        facts = self.mod.read_offense_dates(_filing(text))
        self.assertEqual(len(facts), 1)
        self.assertEqual(facts[0].value, {"start": "2024-05-03", "end": "2024-05-11"})

    def test_keeps_full_date_and_same_month_only_end(self):
        text = (
            "COUNT 1\n"
            "Between May 11, 2024 and May of 2024, in the Western District of Texas, "
            "the defendant did knowingly possess contraband."
        )
        facts = self.mod.read_offense_dates(_filing(text))
        self.assertEqual(len(facts), 1)
        self.assertEqual(facts[0].value, {"start": "2024-05-11", "end": "2024-05"})


if __name__ == "__main__":
    unittest.main()
