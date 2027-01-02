import importlib.util
import sys
import types
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "src/analysis/scope.py"


def _load_scope():
    fake_cl = types.ModuleType("caselinker")
    fake_proc = types.ModuleType("caselinker.processing")
    fake_court = types.ModuleType("caselinker.processing.court")
    fake_case = types.ModuleType("caselinker.processing.court.case")
    fake_case.states = lambda c: []
    fake_court.case = fake_case
    fake_proc.court = fake_court
    fake_cl.processing = fake_proc
    keys = ("caselinker", "caselinker.processing", "caselinker.processing.court", "caselinker.processing.court.case")
    saved = {k: sys.modules.get(k) for k in keys}
    sys.modules["caselinker"] = fake_cl
    sys.modules["caselinker.processing"] = fake_proc
    sys.modules["caselinker.processing.court"] = fake_court
    sys.modules["caselinker.processing.court.case"] = fake_case
    try:
        spec = importlib.util.spec_from_file_location("_scope_under_test", _PATH)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


_MOD = _load_scope()


class TestAnalysisScopeGuards(unittest.TestCase):
    def test_outcome_ignores_non_dict_entries(self):
        out = _MOD._outcome([None, {"status": "sentenced", "charges": ["possession"], "sentences": ["10 years"]}, "bad"], "c1")
        self.assertEqual(out["case_id"], "c1")
        self.assertEqual(out["status"], "sentenced")
        self.assertEqual(_MOD._outcome([None, "bad"], "c1"), {})

    def test_filled_victim_count_ignores_bool_str_and_non_finite(self):
        press = {"id": "p1", "victim_count": None}
        court = [
            {"id": "d1", "victim_count": True, "linked_cases": [{"case_id": "p1", "method": "exact"}]},
            {"id": "d2", "victim_count": float("inf"), "linked_cases": [{"case_id": "p1", "method": "exact"}]},
            {"id": "d3", "victim_count": "3", "linked_cases": [{"case_id": "p1", "method": "exact"}]},
            {"id": "d4", "victim_count": 2, "linked_cases": [{"case_id": "p1", "method": "exact"}]},
        ]
        joined = _MOD._filled(press, court)
        self.assertEqual(joined["victim_count"], 2)

    def test_filled_victim_count_returns_none_when_no_valid_counts(self):
        press = {"id": "p1", "victim_count": None}
        court = [
            {"id": "d1", "victim_count": True, "linked_cases": [{"case_id": "p1", "method": "exact"}]},
            {"id": "d2", "victim_count": float("nan"), "linked_cases": [{"case_id": "p1", "method": "exact"}]},
        ]
        self.assertIsNone(_MOD._filled(press, court)["victim_count"])


if __name__ == "__main__":
    unittest.main()
