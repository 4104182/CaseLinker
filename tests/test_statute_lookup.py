import importlib.util
import unittest
from pathlib import Path


def _load_statute_lookup():
    path = Path(__file__).resolve().parents[1] / "src" / "processing" / "pattern" / "statute_lookup.py"
    spec = importlib.util.spec_from_file_location("caselinker_statute_lookup_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestStatuteLookupAssertions(unittest.TestCase):
    def setUp(self):
        self.mod = _load_statute_lookup()

    def test_zero_and_bool_months_do_not_match_1470_lower_bound(self):
        text = "Charged under 18 U.S.C. § 1470."
        cands = [
            {"value": "0 months", "span_start": 0, "span_end": 8, "extras": {"months": 0}},
            {"value": "0.0 months", "span_start": 0, "span_end": 10, "extras": {"months": 0.0}},
            {"value": "bad", "span_start": 0, "span_end": 3, "extras": {"months": False}},
        ]
        self.assertEqual(self.mod.statute_assertions(text, cands, lambda _s, _e: "unknown"), [])

    def test_skips_non_dict_and_missing_offsets(self):
        text = "Charged under 18 U.S.C. § 1470."
        cands = [
            None,
            {"value": "10 years", "extras": {"months": 120}},
            {"value": "10 years", "span_start": 0, "span_end": 8, "extras": {"months": 120}},
        ]
        res = self.mod.statute_assertions(text, cands, lambda _s, _e: "unknown")
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["extras"]["bound"], "maximum")

    def test_matches_positive_bounds_for_unknown_clause(self):
        text = "Count 1: 18 U.S.C. § 2251."
        cands = [
            {"value": "15 years", "span_start": 0, "span_end": 8, "extras": {"months": 180}},
            {"value": "30 years", "span_start": 9, "span_end": 17, "extras": {"months": 360}},
        ]
        res = self.mod.statute_assertions(text, cands, lambda _s, _e: "unknown")
        self.assertEqual([r["extras"]["bound"] for r in res], ["minimum", "maximum"])


if __name__ == "__main__":
    unittest.main()
