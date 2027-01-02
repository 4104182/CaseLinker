"""Tests for defensive parsing in run.deref.parse_sparql_json_bindings."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "run" / "deref.py"


def _load_deref():
    rdflib_stub = types.ModuleType("rdflib")
    rdflib_stub.Graph = object
    rdflib_stub.URIRef = str
    ns_stub = types.ModuleType("rdflib.namespace")
    ns_stub.RDF = types.SimpleNamespace(type="rdf:type")
    ns_stub.RDFS = types.SimpleNamespace(label="rdfs:label")
    rdflib_stub.namespace = ns_stub
    with mock.patch.dict(sys.modules, {"rdflib": rdflib_stub, "rdflib.namespace": ns_stub}):
        spec = importlib.util.spec_from_file_location("deref_mod_under_test", MODULE_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module


class TestParseSparqlJsonBindings(unittest.TestCase):
    def setUp(self):
        self.mod = _load_deref()

    def test_valid_bindings_returns_uris(self):
        payload = (
            '{"results": {"bindings": ['
            '{"g": {"type": "uri", "value": "https://w3id.org/caselinker/resource/case/1"}},'
            '{"case": {"type": "uri", "value": "https://w3id.org/caselinker/resource/case/2"}},'
            '{"s": {"type": "literal", "value": "ignore-me"}}'
            ']}}'
        )
        self.assertEqual(
            self.mod.parse_sparql_json_bindings(payload),
            [
                "https://w3id.org/caselinker/resource/case/1",
                "https://w3id.org/caselinker/resource/case/2",
            ],
        )

    def test_non_dict_top_level_json_returns_empty(self):
        for payload in ("[]", "123", '"text"', "null", "true"):
            with self.subTest(payload=payload):
                self.assertEqual(self.mod.parse_sparql_json_bindings(payload), [])

    def test_non_dict_results_or_non_list_bindings_returns_empty(self):
        for payload in (
            '{"results": null}',
            '{"results": []}',
            '{"results": "bad"}',
            '{"results": {"bindings": null}}',
            '{"results": {"bindings": {}}}',
            '{"results": {"bindings": "abc"}}',
        ):
            with self.subTest(payload=payload):
                self.assertEqual(self.mod.parse_sparql_json_bindings(payload), [])

    def test_skips_non_dict_rows_and_cells(self):
        payload = (
            '{"results": {"bindings": ['
            'null,'
            '"bad-row",'
            '{"g": "not-a-dict", "case": {"type": "uri", "value": "https://example.org/ok"}},'
            '{"g": {"type": "uri", "value": "https://example.org/ok2"}}'
            ']}}'
        )
        self.assertEqual(
            self.mod.parse_sparql_json_bindings(payload),
            ["https://example.org/ok", "https://example.org/ok2"],
        )

    def test_malformed_or_nonfinite_json_returns_empty(self):
        for payload in ("{bad json", '{"results": NaN}'):
            with self.subTest(payload=payload):
                self.assertEqual(self.mod.parse_sparql_json_bindings(payload), [])


if __name__ == "__main__":
    unittest.main()
