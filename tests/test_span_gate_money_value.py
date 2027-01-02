import ast
import pathlib
import re
import unittest
from typing import Optional

_SPAN_GATE = pathlib.Path(__file__).resolve().parents[1] / "src/processing/field_assertions/span_gate.py"


def _load_money_value():
    source = _SPAN_GATE.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(_SPAN_GATE))
    wanted_names = {"normalize_surface", "money_value"}
    wanted_assigns = {"_APOSTROPHES", "_DASHES"}
    body = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in wanted_names:
            body.append(node)
        elif isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id in wanted_assigns for t in node.targets
        ):
            body.append(node)
    mod = ast.Module(body=body, type_ignores=[])
    ns = {"re": re, "Optional": Optional}
    exec(compile(mod, str(_SPAN_GATE), "exec"), ns)
    return ns["money_value"]


money_value = _load_money_value()


class TestSpanGateMoneyValue(unittest.TestCase):
    def test_valid_amounts_and_scales(self):
        cases = [
            ("$1.2 million", 1_200_000.0),
            ("$1.25 million", 1_250_000.0),
            ("$12 billion", 12_000_000_000.0),
            ("$5,000.50", 5_000.50),
            ("$4,000", 4_000.0),
            ("$7.5 thousand", 7_500.0),
            ("$5,000 fine", 5_000.0),
        ]
        for token, expected in cases:
            with self.subTest(token=token):
                self.assertEqual(money_value(token), expected)

    def test_non_string_inputs_return_none(self):
        for bad in (None, 1000, 12.5, ["$5"], {"$5": 1}):
            with self.subTest(bad=bad):
                self.assertIsNone(money_value(bad))

    def test_whitespace_and_tabs_handled(self):
        self.assertEqual(money_value("\t$1\tmillion\n"), 1_000_000.0)
        self.assertEqual(money_value("  $2,500.50 "), 2_500.50)

    def test_more_than_two_decimals_not_silently_truncated(self):
        self.assertIsNone(money_value("$1.234"))
        self.assertIsNone(money_value("$1.234 million"))

    def test_invalid_strings_return_none(self):
        for bad in ("", "   ", "$,", "$abc", "1000", "$.50"):
            with self.subTest(bad=bad):
                self.assertIsNone(money_value(bad))


if __name__ == "__main__":
    unittest.main()
