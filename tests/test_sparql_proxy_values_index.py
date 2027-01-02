import ast
import unittest
from pathlib import Path
from typing import Optional


def _load_values_index():
    path = Path(__file__).resolve().parents[1] / "run" / "sparql_proxy.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    wanted = {"_keyword_at", "_query_level_values_index"}
    body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
    mod = ast.Module(body=body, type_ignores=[])
    ast.fix_missing_locations(mod)
    ns = {"Optional": Optional}
    exec(compile(mod, str(path), "exec"), ns)
    return ns["_query_level_values_index"]


class TestQueryLevelValuesIndex(unittest.TestCase):
    def setUp(self):
        self.find = _load_values_index()

    def test_less_than_in_having_does_not_swallow_values(self):
        q = "SELECT ?x (COUNT(?y) AS ?c) WHERE { ?x :p ?y } GROUP BY ?x HAVING (?c < 10) VALUES ?x { :s }"
        idx = self.find(q)
        self.assertIsNotNone(idx)
        self.assertTrue(q[idx:].startswith("VALUES ?x"))

    def test_escaped_quote_in_long_string_does_not_close_literal(self):
        # In SPARQL 1.1, \""" inside """...""" escapes the first quote (literal stays open).
        q = 'SELECT ?x WHERE { ?x :p """a \\""" } VALUES ?x { :fake }""" } VALUES ?x { :real }'
        idx = self.find(q)
        self.assertIsNotNone(idx)
        self.assertEqual(q[idx:], "VALUES ?x { :real }")

    def test_iri_containing_values_is_ignored(self):
        q = "SELECT ?x WHERE { ?x <https://example.org/VALUES> ?y }"
        self.assertIsNone(self.find(q))

    def test_inline_values_inside_where_is_ignored(self):
        q = "SELECT ?x WHERE { VALUES ?x { :a :b } ?x :p ?y }"
        self.assertIsNone(self.find(q))


if __name__ == "__main__":
    unittest.main()
