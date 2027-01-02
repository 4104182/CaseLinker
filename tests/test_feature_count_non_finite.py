import importlib.util
import sys
import types
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "run/feature_count.py"


def _load_feature_count():
    fake_caselinker = types.ModuleType("caselinker")
    fake_sources = types.ModuleType("caselinker.sources")
    fake_sources.count_family = lambda: {}
    fake_caselinker.sources = fake_sources
    prev_cl = sys.modules.get("caselinker")
    prev_src = sys.modules.get("caselinker.sources")
    sys.modules["caselinker"] = fake_caselinker
    sys.modules["caselinker.sources"] = fake_sources
    try:
        spec = importlib.util.spec_from_file_location("_feature_count_under_test", _PATH)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        if prev_cl is None:
            sys.modules.pop("caselinker", None)
        else:
            sys.modules["caselinker"] = prev_cl
        if prev_src is None:
            sys.modules.pop("caselinker.sources", None)
        else:
            sys.modules["caselinker.sources"] = prev_src


fc = _load_feature_count()


class TestFeatureCountNonFinite(unittest.TestCase):
    def test_valid_counts_preserved(self):
        case = {
            "victim_count": 3,
            "evidence_volume": {"images": 10, "videos": 2, "storage_size": "5 GB"},
        }
        self.assertEqual(fc.count_case_attributes(case), 4)

    def test_victim_count_ignores_non_finite_and_bool(self):
        for bad in (float("inf"), float("-inf"), float("nan"), True, False, 0, -2, None):
            with self.subTest(bad=bad):
                self.assertEqual(fc.count_case_attributes({"victim_count": bad}), 0)

    def test_evidence_volume_ignores_non_finite_floats(self):
        case = {
            "evidence_volume": {
                "images": float("nan"),
                "videos": float("inf"),
                "storage_size": float("-inf"),
            }
        }
        self.assertEqual(fc.count_case_attributes(case), 0)

    def test_filled_helper_rejects_non_finite_floats(self):
        self.assertFalse(fc._filled(float("nan")))
        self.assertFalse(fc._filled(float("inf")))
        self.assertFalse(fc._filled(float("-inf")))
        self.assertTrue(fc._filled(12))
        self.assertTrue(fc._filled("100 MB"))


if __name__ == "__main__":
    unittest.main()
