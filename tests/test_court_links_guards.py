"""Targeted tests for opened() and too_old() guards in src/linkage/court_links.py."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


def _load_module():
    path = Path(__file__).resolve().parents[1] / "src" / "linkage" / "court_links.py"
    spec = importlib.util.spec_from_file_location("court_links_guards_test", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    people_mask = types.ModuleType("caselinker.processing.field_assertions.people_mask")
    people_mask._ordinary = lambda: frozenset()  # type: ignore[attr-defined]
    people_mask.NAME_SUFFIXES = frozenset()  # type: ignore[attr-defined]
    districts = types.ModuleType("caselinker.linkage.districts")
    districts.resolve_district = lambda *a, **kw: None  # type: ignore[attr-defined]
    stubs = {
        "caselinker.linkage": types.ModuleType("caselinker.linkage"),
        "caselinker.linkage.districts": districts,
        "caselinker.linkage.engine": types.SimpleNamespace(_STATE=None, extract_dockets=lambda *a, **kw: []),
        "caselinker.processing.court": types.ModuleType("caselinker.processing.court"),
        "caselinker.processing.court.facts": types.SimpleNamespace(is_child_offense=lambda *a, **kw: False),
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.processing": types.ModuleType("caselinker.processing"),
        "caselinker.processing.field_assertions": types.ModuleType("caselinker.processing.field_assertions"),
        "caselinker.processing.field_assertions.people_mask": people_mask,
        "court_links_guards_test": mod,
    }
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


class CourtLinksGuardsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def test_too_old_valid_cases(self) -> None:
        self.assertTrue(self.mod.too_old("2020-05-01", 2022))
        self.assertFalse(self.mod.too_old("2021-05-01", 2022))
        self.assertFalse(self.mod.too_old("2022-05-01", 2022))
        self.assertFalse(self.mod.too_old(None, 2022))

    def test_too_old_unicode_superscript_does_not_crash(self) -> None:
        self.assertFalse(self.mod.too_old("202²-01-01", 2025))

    def test_too_old_bool_year_returns_false(self) -> None:
        self.assertFalse(self.mod.too_old("0000-01-01", True))

    def test_opened_skips_filing_with_empty_pages(self) -> None:
        record = {
            "filings": [
                {"pages": []},
                {"pages": [{"text": "Case 1:23-cr-00123-ABC Document 1"}]},
            ]
        }
        self.assertEqual(self.mod.opened(record), 2023)


if __name__ == "__main__":
    unittest.main()
