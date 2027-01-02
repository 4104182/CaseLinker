"""Regression tests for non-finite Crawl-delay values in collector.http_policy."""
from __future__ import annotations

import math
import unittest

from collector.http_policy import _parse_robots


class TestHttpPolicyCrawlDelay(unittest.TestCase):
    def test_ignores_nonfinite_crawl_delay_values(self) -> None:
        for bad in ("inf", "-inf", "nan", "Infinity", "NaN"):
            with self.subTest(value=bad):
                _rules, delay = _parse_robots(f"User-agent: *\nCrawl-delay: {bad}\n")
                self.assertTrue(math.isfinite(delay))
                self.assertEqual(delay, 0.0)

    def test_nonfinite_crawl_delay_does_not_overwrite_valid_delay(self) -> None:
        for bad in ("inf", "-inf", "nan"):
            with self.subTest(value=bad):
                body = f"User-agent: *\nCrawl-delay: 5\nCrawl-delay: {bad}\n"
                _rules, delay = _parse_robots(body)
                self.assertEqual(delay, 5.0)

    def test_finite_crawl_delay_still_parsed_and_clamped(self) -> None:
        _rules, delay = _parse_robots("User-agent: *\nCrawl-delay: 2.5\n")
        self.assertEqual(delay, 2.5)
        _rules, neg_delay = _parse_robots("User-agent: *\nCrawl-delay: -3\n")
        self.assertEqual(neg_delay, 0.0)


if __name__ == "__main__":
    unittest.main()
