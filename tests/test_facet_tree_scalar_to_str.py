"""Tests for _scalar_to_str fallback when json.dumps raises ValueError."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "src" / "storage" / "facet_tree.py"


def _load_facet_tree():
    utils_stub = types.ModuleType("caselinker.storage.case_storage_utils")
    utils_stub.investigation_types_for_case = lambda c: []
    mods = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.storage": types.ModuleType("caselinker.storage"),
        "caselinker.storage.case_storage_utils": utils_stub,
    }
    with mock.patch.dict(sys.modules, mods):
        spec = importlib.util.spec_from_file_location("facet_tree_mod_under_test", MODULE_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module


class TestFacetTreeScalarToStr(unittest.TestCase):
    def setUp(self):
        self.mod = _load_facet_tree()

    def test_dict_with_non_finite_float_falls_back_to_str(self):
        for bad in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=bad):
                out = self.mod._scalar_to_str({"score": bad})
                self.assertIsInstance(out, str)
                self.assertIn("score", out)

    def test_circular_dict_falls_back_to_str(self):
        d = {}
        d["self"] = d
        out = self.mod._scalar_to_str(d)
        self.assertIsInstance(out, str)
        self.assertIn("self", out)

    def test_normal_dict_serializes_as_json(self):
        self.assertEqual(self.mod._scalar_to_str({"b": 2, "a": 1}), '{"a": 1, "b": 2}')

    def test_named_dict_prefers_label_key(self):
        self.assertEqual(self.mod._scalar_to_str({"name": "FBI", "score": float("nan")}), "FBI")


if __name__ == "__main__":
    unittest.main()
