import ast
import json
import unittest
from pathlib import Path
from typing import Any, Dict, List


def _load_parse_constraints():
    path = Path(__file__).resolve().parents[1] / "caselinker_mcp" / "facet_local.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    wanted = {"_reject_json_constant", "_parse_constraints"}
    body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
    mod = ast.Module(body=body, type_ignores=[])
    ast.fix_missing_locations(mod)
    ns: Dict[str, Any] = {
        "Any": Any,
        "Dict": Dict,
        "List": List,
        "json": json,
        "DEFAULT_FACET_ORDER": (("status", "Status"), ("case_topics", "Topics")),
    }
    exec(compile(mod, str(path), "exec"), ns)
    return ns["_parse_constraints"]


class TestParseConstraints(unittest.TestCase):
    def setUp(self):
        self.parse = _load_parse_constraints()

    def test_dict_string_value_not_split_into_characters(self):
        self.assertEqual(
            self.parse({"status": "sentenced"}),
            {"status": ["sentenced"]},
        )

    def test_dict_scalar_value_does_not_raise_type_error(self):
        self.assertEqual(
            self.parse({"status": 123}),
            {"status": ["123"]},
        )

    def test_dict_list_strips_and_drops_none_or_blank(self):
        self.assertEqual(
            self.parse({"status": [" sentenced ", None, "", "   "]}),
            {"status": ["sentenced"]},
        )

    def test_empty_or_all_blank_list_omitted(self):
        self.assertEqual(self.parse({"status": [None, "   "]}), {})
        self.assertEqual(self.parse('{"status": [null, "  "]}'), {})

    def test_json_string_valid_and_invalid(self):
        self.assertEqual(
            self.parse('{"status": ["sentenced", "arrested"], "case_topics": "csam"}'),
            {"status": ["sentenced", "arrested"], "case_topics": ["csam"]},
        )
        with self.assertRaises(ValueError):
            self.parse('{"unknown_field": ["x"]}')
        with self.assertRaises(ValueError):
            self.parse('{"status": NaN}')


if __name__ == "__main__":
    unittest.main()
