"""Targeted tests for victim_age_span in src/processing/pattern/pattern_processing.py."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from typing import Any, Dict, Optional


def _load_victim_age_span():
    path = Path(__file__).resolve().parents[1] / "src" / "processing" / "pattern" / "pattern_processing.py"
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    fn_node = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "victim_age_span"
    )
    mod_ast = ast.Module(body=[fn_node], type_ignores=[])
    ns: Dict[str, Any] = {"Any": Any, "Dict": Dict, "Optional": Optional}
    exec(compile(mod_ast, str(path), "exec"), ns)
    return ns["victim_age_span"]


class VictimAgeSpanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fn = staticmethod(_load_victim_age_span())

    def test_valid_ages_and_span(self) -> None:
        self.assertEqual(
            self.fn({"ages": [12, 15], "age_range": {"min": 10, "max": 16}}),
            {"min": 10, "max": 16},
        )

    def test_non_dict_returns_none(self) -> None:
        self.assertIsNone(self.fn("unknown"))
        self.assertIsNone(self.fn(None))

    def test_bool_ages_and_span_bounds_are_excluded(self) -> None:
        self.assertEqual(
            self.fn({"ages": [True, False, 14], "age_range": {"min": False, "max": True}}),
            {"min": 14, "max": 14},
        )
        self.assertIsNone(
            self.fn({"ages": [True, False], "age_range": {"min": False, "max": True}})
        )

    def test_non_sequence_ages_does_not_crash(self) -> None:
        self.assertEqual(
            self.fn({"ages": 14, "age_range": {"min": 10, "max": 16}}),
            {"min": 10, "max": 16},
        )
        self.assertIsNone(self.fn({"ages": 14}))


if __name__ == "__main__":
    unittest.main()
