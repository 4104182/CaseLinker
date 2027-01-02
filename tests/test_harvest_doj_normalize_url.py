"""Regression tests for URL normalization order in harvest_doj_press."""

import unittest

from collector.harvest_doj_press import _normalize_url


class HarvestDojNormalizeUrlTests(unittest.TestCase):
    def test_trailing_slash_before_query_is_stripped(self):
        self.assertEqual(
            _normalize_url("https://www.justice.gov/opa/pr/example/?utm_source=email"),
            "https://www.justice.gov/opa/pr/example",
        )

    def test_trailing_slash_before_fragment_is_stripped(self):
        self.assertEqual(
            _normalize_url("http://justice.gov/opa/pr/example/#top"),
            "https://www.justice.gov/opa/pr/example",
        )

    def test_fragment_before_question_mark_is_stripped(self):
        self.assertEqual(
            _normalize_url("https://justice.gov/opa/pr/example/#section?x=1"),
            "https://www.justice.gov/opa/pr/example",
        )

    def test_equivalent_urls_normalize_identically(self):
        variants = [
            "http://justice.gov/usao-sdca/pr/case-1",
            "https://www.justice.gov/usao-sdca/pr/case-1/",
            "https://justice.gov/usao-sdca/pr/case-1/?ref=api#main",
            "  HTTP://WWW.JUSTICE.GOV/USAO-SDCA/PR/CASE-1/?a=1  ",
        ]
        normalized = {_normalize_url(u) for u in variants}
        self.assertEqual(normalized, {"https://www.justice.gov/usao-sdca/pr/case-1"})

    def test_empty_and_none_return_empty_string(self):
        self.assertEqual(_normalize_url(""), "")
        self.assertEqual(_normalize_url(None), "")


if __name__ == "__main__":
    unittest.main()
