"""Targeted tests for canonical_url in collector/harvest_doj_press.py."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


def _load_module():
    path = Path(__file__).resolve().parents[1] / "collector" / "harvest_doj_press.py"
    fake_requests = types.ModuleType("requests")
    fake_requests.get = None  # type: ignore[attr-defined]
    fake_pypdf = types.ModuleType("pypdf")
    fake_pypdf.PdfReader = object  # type: ignore[attr-defined]

    spec = importlib.util.spec_from_file_location("harvest_doj_press_url_test", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    stubs = {
        "requests": fake_requests,
        "pypdf": fake_pypdf,
        "harvest_doj_press_url_test": mod,
    }
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


class CanonicalUrlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def test_lowercase_apex_justice_gov(self) -> None:
        self.assertEqual(
            self.mod.canonical_url("https://justice.gov/opa/pr/sample"),
            "https://www.justice.gov/opa/pr/sample",
        )

    def test_uppercase_apex_justice_gov_is_canonicalized(self) -> None:
        self.assertEqual(
            self.mod.canonical_url("https://JUSTICE.GOV/opa/pr/sample"),
            "https://www.justice.gov/opa/pr/sample",
        )

    def test_mixed_case_with_query_does_not_corrupt_query(self) -> None:
        self.assertEqual(
            self.mod.canonical_url("http://Justice.Gov/opa/pr/sample?ref=http://justice.gov/a"),
            "http://www.justice.gov/opa/pr/sample?ref=http://justice.gov/a",
        )

    def test_relative_and_scheme_relative_urls(self) -> None:
        self.assertEqual(
            self.mod.canonical_url("/opa/pr/sample"),
            "https://www.justice.gov/opa/pr/sample",
        )
        self.assertEqual(
            self.mod.canonical_url("//JUSTICE.GOV/opa/pr/sample"),
            "https://www.justice.gov/opa/pr/sample",
        )

    def test_other_host_and_empty_unchanged(self) -> None:
        self.assertEqual(self.mod.canonical_url(""), "")
        self.assertEqual(
            self.mod.canonical_url("https://example.org/r?u=https://justice.gov/x"),
            "https://example.org/r?u=https://justice.gov/x",
        )


if __name__ == "__main__":
    unittest.main()
