"""Regression tests for input guards in source_url_continuations."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "src" / "processing" / "source_url_continuations.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("source_url_continuations_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class SourceUrlContinuationsGuardsTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_normalize_spaced_url_path_line_valid_and_rejects(self):
        self.assertEqual(
            self.mod.normalize_spaced_url_path_line("macoupin county release."),
            "macoupin county release",
        )
        self.assertEqual(
            self.mod.normalize_spaced_url_path_line("report file.pdf"),
            "report file.pdf",
        )
        self.assertIsNone(self.mod.normalize_spaced_url_path_line("FOR IMMEDIATE RELEASE"))

    def test_normalize_spaced_url_path_line_non_string(self):
        for bad in (None, 123, ["a b"], {"k": "v"}, True):
            with self.subTest(bad=bad):
                self.assertIsNone(self.mod.normalize_spaced_url_path_line(bad))

    def test_consume_same_line_slug_after_url_valid(self):
        url, count = self.mod.consume_same_line_slug_after_url(
            "https://example.org/202109-16",
            "macoupin county release",
        )
        self.assertEqual(url, "https://example.org/202109-16 macoupin county release")
        self.assertEqual(count, 1)

    def test_consume_same_line_slug_after_url_non_string(self):
        for bad_url, bad_tail in ((None, "macoupin county"), ("https://example.org/202109-16", None), (123, "a b"), ("https://example.org/202109-16", 456)):
            with self.subTest(bad_url=bad_url, bad_tail=bad_tail):
                self.assertEqual(
                    self.mod.consume_same_line_slug_after_url(bad_url, bad_tail),
                    (bad_url, 0),
                )

    def test_try_append_source_url_continuation_valid(self):
        self.assertEqual(
            self.mod.try_append_source_url_continuation("https://example.org/a", "b/c.pdf", 0),
            ("b/c.pdf", False),
        )
        self.assertEqual(
            self.mod.try_append_source_url_continuation("https://example.org/202109-16", "macoupin county", 0),
            (" macoupin county", True),
        )
        self.assertIsNone(
            self.mod.try_append_source_url_continuation("https://example.org/202109-16", "extra line", 2)
        )

    def test_try_append_source_url_continuation_non_string_and_bad_count(self):
        for args in (
            (None, "macoupin county", 0),
            ("https://example.org/202109-16", None, 0),
            ("https://example.org/202109-16", 123, 0),
            (123, "macoupin county", 0),
            ("https://example.org/202109-16", "macoupin county", "1"),
            ("https://example.org/202109-16", "macoupin county", None),
            ("https://example.org/202109-16", "macoupin county", True),
        ):
            with self.subTest(args=args):
                self.assertIsNone(self.mod.try_append_source_url_continuation(*args))


if __name__ == "__main__":
    unittest.main()
