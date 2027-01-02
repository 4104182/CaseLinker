import importlib.util
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "src/processing/field_assertions/resolution.py"
_SPEC = importlib.util.spec_from_file_location("_resolution_under_test", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
_vote = _MOD._vote


class TestResolutionVoteGuards(unittest.TestCase):
    def test_valid_single_and_multi_family_votes(self):
        v1 = _vote([{"method": "regex", "role": "victim", "confidence": 0.8}])
        self.assertEqual(v1["state"], "resolved")
        v2 = _vote([{"method": "regex", "role": "victim", "confidence": 0.4}])
        self.assertEqual(v2["state"], "weak")
        v3 = _vote([
            {"method": "regex", "role": "victim", "confidence": 0.5},
            {"method": "llm", "role": "victim", "confidence": 0.5},
        ])
        self.assertEqual(v3["state"], "agreed")

    def test_nan_first_does_not_mask_valid_confidence(self):
        v = _vote([
            {"method": "regex", "role": "victim", "confidence": float("nan")},
            {"method": "spacy_token", "role": "victim", "confidence": 0.9},
        ])
        self.assertEqual(v["state"], "resolved")

    def test_bool_and_inf_confidence_do_not_promote_to_resolved(self):
        for bad in (True, float("inf"), float("-inf"), "0.9", "high"):
            with self.subTest(bad=bad):
                v = _vote([{"method": "regex", "role": "victim", "confidence": bad}])
                self.assertEqual(v["state"], "weak")

    def test_non_dict_extras_does_not_crash(self):
        for bad_extras in ("raw", ["weak"], 123, True):
            with self.subTest(bad_extras=bad_extras):
                v = _vote([
                    {"method": "regex", "role": "victim", "confidence": 0.5, "extras": bad_extras},
                    {"method": "llm", "role": "victim", "confidence": 0.5, "extras": None},
                ])
                self.assertEqual(v["state"], "agreed")


if __name__ == "__main__":
    unittest.main()
