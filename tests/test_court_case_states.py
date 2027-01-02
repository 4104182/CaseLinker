"""Targeted tests for states() type guards in src/processing/court/case.py."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


def _load_module():
    path = Path(__file__).resolve().parents[1] / "src" / "processing" / "court" / "case.py"
    court_links = types.ModuleType("caselinker.linkage.court_links")
    court_links.court_keys = lambda *a, **kw: []  # type: ignore[attr-defined]
    court_links.defendant_keys = lambda *a, **kw: []  # type: ignore[attr-defined]
    court_links.opened = lambda *a, **kw: None  # type: ignore[attr-defined]

    facts = types.ModuleType("caselinker.processing.court.facts")
    facts.CHARGING = set()  # type: ignore[attr-defined]
    facts.JUDGMENTS = set()  # type: ignore[attr-defined]
    facts.Fact = object  # type: ignore[attr-defined]
    facts.is_child_offense = lambda *a, **kw: False  # type: ignore[attr-defined]
    facts.offense = lambda *a, **kw: None  # type: ignore[attr-defined]
    facts.read_facts = lambda *a, **kw: []  # type: ignore[attr-defined]

    snippets = types.ModuleType("caselinker.processing.court.snippets")
    snippets.Snippets = object  # type: ignore[attr-defined]

    terms = types.ModuleType("caselinker.processing.terms")
    terms.wording = lambda *a, **kw: {}  # type: ignore[attr-defined]

    spec = importlib.util.spec_from_file_location("court_case_states_test", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    stubs = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.linkage": types.ModuleType("caselinker.linkage"),
        "caselinker.linkage.court_links": court_links,
        "caselinker.processing": types.ModuleType("caselinker.processing"),
        "caselinker.processing.court": types.ModuleType("caselinker.processing.court"),
        "caselinker.processing.court.facts": facts,
        "caselinker.processing.court.snippets": snippets,
        "caselinker.processing.terms": terms,
        "court_case_states_test": mod,
    }
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


class CourtCaseStatesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def test_valid_federal_districts(self) -> None:
        case = {
            "extracted_features": {
                "legal_context": {
                    "federal_districts": [
                        "Northern District of California",
                        "District of Columbia",
                        "Southern District of New York",
                    ]
                }
            }
        }
        self.assertEqual(
            self.mod.states(case),
            ["California", "District of Columbia", "New York"],
        )

    def test_non_dict_extracted_features_returns_empty(self) -> None:
        self.assertEqual(self.mod.states({"extracted_features": "raw-json"}), [])

    def test_non_dict_legal_context_returns_empty(self) -> None:
        self.assertEqual(
            self.mod.states({"extracted_features": {"legal_context": ["bad"]}}), []
        )

    def test_non_str_district_entry_is_skipped(self) -> None:
        case = {
            "extracted_features": {
                "legal_context": {
                    "federal_districts": [None, 123, "Eastern District of Virginia"]
                }
            }
        }
        self.assertEqual(self.mod.states(case), ["Virginia"])

    def test_non_iterable_or_string_federal_districts_returns_empty(self) -> None:
        self.assertEqual(
            self.mod.states(
                {"extracted_features": {"legal_context": {"federal_districts": 42}}}
            ),
            [],
        )
        self.assertEqual(
            self.mod.states(
                {
                    "extracted_features": {
                        "legal_context": {"federal_districts": "District of Columbia"}
                    }
                }
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main()
