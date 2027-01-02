"""Regression tests for f-string interpolation of _APOS in agency_possessive_repair."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "src" / "processing" / "agency_possessive_repair.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("agency_possessive_repair_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class AgencyPossessiveRepairRegexTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_tier_c_ceos_dedup_regex_interpolates_apos(self):
        self.assertNotIn("{_APOS}", self.mod._TIER_C_CEOS_DEDUP.pattern)
        self.assertIsNotNone(
            self.mod._TIER_C_CEOS_DEDUP.match("Justice Department's Child Exploitation and Obscenity Section")
        )
        self.assertIsNotNone(
            self.mod._TIER_C_CEOS_DEDUP.match("Justice Department\u2019s Child Exploitation and Obscenity Section")
        )

    def test_prefixed_yost_bci_maps_to_ohio_bci(self):
        self.assertEqual(
            self.mod.apply_possessive_tier_fixes("Attorney General Yost's Bureau of Criminal Investigation"),
            self.mod.OH_BCI,
        )
        self.assertEqual(
            self.mod.apply_possessive_tier_fixes("AG Yost\u2019s Bureau of Criminal Investigation"),
            self.mod.OH_BCI,
        )

    def test_canonicalize_unified_units_matches_yost_murrill_and_general(self):
        self.assertEqual(
            self.mod._canonicalize_unified_units(
                "AG Yost's Bureau of Criminal Investigation",
                "ag yost's bureau of criminal investigation",
            ),
            self.mod.OH_BCI,
        )
        self.assertEqual(
            self.mod._canonicalize_unified_units(
                "General's Office Bureau of Criminal Investigation",
                "general's office bureau of criminal investigation",
            ),
            self.mod.OH_BCI,
        )
        self.assertEqual(
            self.mod._canonicalize_unified_units(
                "AG Murrill's Louisiana Bureau of Investigation",
                "ag murrill's louisiana bureau of investigation",
            ),
            self.mod.LA_LBI,
        )

    def test_no_literal_apos_placeholder_in_source_regexes(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        self.assertNotIn('r"^justice department{_APOS}', source)
        self.assertNotIn('r"murrill{_APOS}', source)
        self.assertNotIn('r"\\byost{_APOS}', source)
        self.assertNotIn('r"^general{_APOS}', source)

    def test_texas_bci_and_unrelated_possessives_unchanged(self):
        self.assertEqual(
            self.mod.apply_possessive_tier_fixes("Texas Bureau of Criminal Investigation"),
            "Texas Bureau of Criminal Investigation",
        )
        self.assertEqual(
            self.mod.apply_possessive_tier_fixes("Cook County Sheriff's Office"),
            "Cook County Sheriff's Office",
        )


if __name__ == "__main__":
    unittest.main()
