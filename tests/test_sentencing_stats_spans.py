import ast
import unittest
from pathlib import Path
from typing import Any, Dict, List, Sequence


def _load_spans():
    path = Path(__file__).resolve().parents[1] / "caselinker_mcp" / "sentencing_stats.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    wanted = {"_norm", "_spans"}
    body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
    mod = ast.Module(body=body, type_ignores=[])
    ast.fix_missing_locations(mod)

    class _StubSg:
        @staticmethod
        def normalize_surface(s: str) -> str:
            return s

    ns: Dict[str, Any] = {
        "Any": Any,
        "Dict": Dict,
        "List": List,
        "Sequence": Sequence,
        "sg": _StubSg(),
    }
    exec(compile(mod, str(path), "exec"), ns)
    return ns["_spans"]


class TestSentencingStatsSpans(unittest.TestCase):
    def setUp(self):
        self.spans = _load_spans()

    def test_excludes_missing_or_none_span_end(self):
        final = {"imposed": ["10 years"]}
        assertions = [
            {"role": "imposed", "value": "10 years", "span_start": 5, "span_end": None},
            {"role": "imposed", "value": "10 years", "span_start": 5},
            {"role": "imposed", "value": "10 years", "span_start": 5, "span_end": 13},
        ]
        result = self.spans(final, assertions, "imposed")
        self.assertEqual(result, [assertions[2]])

    def test_excludes_bool_and_inverted_or_negative_bounds(self):
        final = {"imposed": ["10 years"]}
        assertions = [
            {"role": "imposed", "value": "10 years", "span_start": True, "span_end": 10},
            {"role": "imposed", "value": "10 years", "span_start": 10, "span_end": 5},
            {"role": "imposed", "value": "10 years", "span_start": -1, "span_end": 5},
            {"role": "imposed", "value": "10 years", "span_start": "5", "span_end": "13"},
            {"role": "imposed", "value": "10 years", "span_start": 0, "span_end": 8},
        ]
        result = self.spans(final, assertions, "imposed")
        self.assertEqual(result, [assertions[4]])

    def test_skips_non_dict_assertions(self):
        final = {"imposed": ["5 years"]}
        assertions = [None, "bad", {"role": "imposed", "value": "5 years", "span_start": 0, "span_end": 7}]
        result = self.spans(final, assertions, "imposed")
        self.assertEqual(result, [assertions[2]])


if __name__ == "__main__":
    unittest.main()
