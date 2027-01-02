"""Regression tests for non-finite and bool timeout handling in sparql_tool.clamp_timeout_s."""
from __future__ import annotations

import sys
import types
import unittest

try:
    from caselinker_mcp.sparql_tool import _DEFAULT_TIMEOUT_S, clamp_timeout_s
except ModuleNotFoundError:
    _stubs: dict[str, types.ModuleType] = {}
    for _name in ("httpx", "rdflib", "rdflib.query", "sparql_proxy"):
        if _name not in sys.modules:
            _mod = types.ModuleType(_name)
            sys.modules[_name] = _mod
            _stubs[_name] = _mod
    if "rdflib" in _stubs:
        for _attr in ("BNode", "Literal", "URIRef"):
            setattr(_stubs["rdflib"], _attr, object)
    if "rdflib.query" in _stubs:
        _stubs["rdflib.query"].Result = object
    if "sparql_proxy" in _stubs:
        _stubs["sparql_proxy"].DEFAULT_LIMIT = 1000
        _stubs["sparql_proxy"].MAX_LIMIT = 10000
        _stubs["sparql_proxy"].SparqlRejected = Exception
        _stubs["sparql_proxy"].prepare_sparql_query = lambda q, *a, **kw: q
    try:
        from caselinker_mcp.sparql_tool import _DEFAULT_TIMEOUT_S, clamp_timeout_s
    finally:
        for _name in _stubs:
            sys.modules.pop(_name, None)


class TestSparqlToolClampTimeout(unittest.TestCase):
    def test_nonfinite_bool_and_invalid_fall_back_to_default(self) -> None:
        for bad in (float("nan"), float("inf"), float("-inf"), "nan", "inf", "-inf", True, False, None, "abc"):
            with self.subTest(timeout_s=bad):
                self.assertEqual(clamp_timeout_s(bad), _DEFAULT_TIMEOUT_S)

    def test_finite_values_are_clamped_to_bounds(self) -> None:
        self.assertEqual(clamp_timeout_s(0), 1.0)
        self.assertEqual(clamp_timeout_s(-10), 1.0)
        self.assertEqual(clamp_timeout_s(45.5), 45.5)
        self.assertEqual(clamp_timeout_s("120"), 120.0)
        self.assertEqual(clamp_timeout_s(9999), 600.0)


if __name__ == "__main__":
    unittest.main()
