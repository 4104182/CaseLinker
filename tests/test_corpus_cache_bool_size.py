"""Regression tests for bool-as-int handling in run/corpus_cache.py."""

from __future__ import annotations

import unittest

import run.corpus_cache as corpus_cache


class TestCorpusCacheBoolSize(unittest.TestCase):
    def test_bool_size_does_not_shadow_int_n(self) -> None:
        current = {"gbi_2025_001", "gbi_2025_002"}
        payload = {
            "case_groups": [
                {
                    "size": True,
                    "n": 2,
                    "cases": ["gbi_2025_001"],
                }
            ]
        }
        self.assertFalse(corpus_cache.payload_matches_corpus(payload, current))


if __name__ == "__main__":
    unittest.main()
