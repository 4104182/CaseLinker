import ast
import unittest
from pathlib import Path
from typing import Dict


def _load_gate_assertion():
    path = Path(__file__).resolve().parents[1] / "src" / "processing" / "field_assertions" / "assertions.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    fn = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "gate_assertion"
    )
    mod = ast.Module(body=[fn], type_ignores=[])
    ast.fix_missing_locations(mod)

    class _StubResolution:
        @staticmethod
        def family_of(_a):
            return "test"

    ns = {"Dict": Dict, "resolution": _StubResolution()}
    exec(compile(mod, str(path), "exec"), ns)
    return ns["gate_assertion"]


class TestGateAssertionOffsets(unittest.TestCase):
    def setUp(self):
        self.gate = _load_gate_assertion()

    def test_bool_offsets_rejected_as_bad_offsets(self):
        res = self.gate(
            "2024-01-01",
            {"field": "date", "value": "2", "span_start": False, "span_end": True},
        )
        self.assertEqual(res["span_ok"], 0)
        self.assertEqual(res["extras"]["gate_reason"], "bad_offsets")
        self.assertIsNone(res["span_start"])
        self.assertIsNone(res["span_end"])
        self.assertIsNone(res["span_text"])

    def test_str_and_float_offsets_rejected_without_type_error(self):
        for start, end in (("0", "4"), (0.0, 4.0), (0, 4.5)):
            res = self.gate(
                "2024-01-01",
                {"field": "date", "value": "2024", "span_start": start, "span_end": end},
            )
            self.assertEqual(res["span_ok"], 0)
            self.assertEqual(res["extras"]["gate_reason"], "bad_offsets")

    def test_non_str_text_rejected_without_type_error(self):
        res = self.gate(
            None,
            {"field": "date", "value": "2024", "span_start": 0, "span_end": 4},
        )
        self.assertEqual(res["span_ok"], 0)
        self.assertEqual(res["extras"]["gate_reason"], "bad_offsets")

    def test_valid_int_offsets_pass(self):
        res = self.gate(
            "2024-01-01",
            {"field": "date", "value": "2024-01-01", "span_start": 0, "span_end": 10},
        )
        self.assertEqual(res["span_ok"], 1)
        self.assertEqual(res["span_text"], "2024-01-01")
        self.assertEqual(res["extras"]["gate_reason"], "date_mention")


if __name__ == "__main__":
    unittest.main()
