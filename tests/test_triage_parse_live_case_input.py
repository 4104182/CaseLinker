import ast
import pathlib
import re
import unittest
from typing import Any, Dict, List, Tuple

_PATH = pathlib.Path(__file__).resolve().parents[1] / "src/analysis/triage.py"


def _load_parse_live_case_input():
    source = _PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(_PATH))
    body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "parse_live_case_input"]
    mod = ast.Module(body=body, type_ignores=[])
    ns = {"re": re, "Any": Any, "Dict": Dict, "List": List, "Tuple": Tuple}
    exec(compile(mod, str(_PATH), "exec"), ns)
    return ns["parse_live_case_input"]


parse_live_case_input = _load_parse_live_case_input()


class TestTriageParseLiveCaseInput(unittest.TestCase):
    def test_valid_single_and_multi_case_inputs(self):
        self.assertEqual(
            parse_live_case_input("Single narrative text"),
            [{"case_number": 1, "text": "Single narrative text"}],
        )
        self.assertEqual(
            parse_live_case_input("Case 1: Alpha\r\nCase 2: Beta"),
            [
                {"case_number": 1, "text": "Alpha"},
                {"case_number": 2, "text": "Beta"},
            ],
        )

    def test_non_string_inputs_return_empty_list(self):
        for bad in (None, "", "   ", 123, ["Case 1: Alpha"], {"text": "Alpha"}):
            with self.subTest(bad=bad):
                self.assertEqual(parse_live_case_input(bad), [])

    def test_empty_case_blocks_are_skipped(self):
        self.assertEqual(parse_live_case_input("Case 1:   "), [])
        self.assertEqual(
            parse_live_case_input("Case 1:\n\nCase 2: Real narrative"),
            [{"case_number": 2, "text": "Real narrative"}],
        )


if __name__ == "__main__":
    unittest.main()
