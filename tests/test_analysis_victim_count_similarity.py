"""Tests that _feat_similarity ignores non-finite, negative, and bool victim_count values."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "src" / "analysis" / "analysis.py"


def _load_analysis():
    pk = types.ModuleType("caselinker.processing.pattern.platform_kinds")
    pk.is_generic_platform_tag = lambda p: False
    mods = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.processing": types.ModuleType("caselinker.processing"),
        "caselinker.processing.pattern": types.ModuleType("caselinker.processing.pattern"),
        "caselinker.processing.pattern.platform_kinds": pk,
    }
    with mock.patch.dict(sys.modules, mods):
        spec = importlib.util.spec_from_file_location("analysis_mod_under_test", MODULE_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module


def _feat(victim_count, *, rso=False):
    return {
        "platforms": frozenset(),
        "age_range": None,
        "victim_count": victim_count,
        "pa_set": frozenset(),
        "pa_avg": None,
        "multi_perp": False,
        "rso": rso,
        "block": "",
        "rel": frozenset(),
        "inv_type": "",
        "agencies": frozenset(),
        "topics": frozenset(),
        "severity": frozenset(),
    }


class TestAnalysisVictimCountSimilarity(unittest.TestCase):
    def setUp(self):
        self.mod = _load_analysis()

    def test_valid_equal_victim_counts_increase_score(self):
        score = self.mod._feat_similarity(_feat(2, rso=False), _feat(2, rso=True))
        self.assertAlmostEqual(score, 0.5)

    def test_valid_proportional_victim_counts(self):
        score = self.mod._feat_similarity(_feat(2, rso=False), _feat(4, rso=True))
        self.assertAlmostEqual(score, 0.25)

    def test_invalid_victim_counts_are_ignored(self):
        pairs = [
            (2, float("nan")),
            (float("nan"), 2),
            (float("inf"), float("inf")),
            (2, float("inf")),
            (-2, 2),
            (True, 1),
        ]
        # With rso equal (1.0), any valid victim_count changes demo_sim/demo_count away from 1.0
        # unless it equals 1.0; use rso unequal (0.0) and check exact baseline 0.0 AND
        # rso equal (1.0) so even a wrongly-added 0.0 term changes 1/1 -> 1/2 (0.5).
        for a, b in pairs:
            with self.subTest(a=a, b=b):
                self.assertEqual(self.mod._feat_similarity(_feat(a, rso=False), _feat(b, rso=True)), 0.0)
                self.assertEqual(self.mod._feat_similarity(_feat(a, rso=True), _feat(b, rso=True)), 1.0)


if __name__ == "__main__":
    unittest.main()
