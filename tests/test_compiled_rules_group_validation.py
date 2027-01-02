"""Tests that compiled_rules.validate_proposal validates capture group index."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "src" / "processing" / "field_assertions" / "compiled_rules.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("compiled_rules_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class TestCompiledRulesGroupValidation(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_valid_group_passes(self):
        proposal = {"field": "age", "regex": r"aged (\d{1,2})", "group": 1}
        self.assertIsNone(self.mod.validate_proposal(proposal, ["aged 12"]))

    def test_rejects_negative_group_index(self):
        proposal = {"field": "age", "regex": r"aged (\d{1,2})", "group": -1}
        err = self.mod.validate_proposal(proposal, ["aged 12"])
        self.assertIsInstance(err, str)
        self.assertTrue(err)

    def test_rejects_bool_group_index(self):
        for bad in (True, False):
            with self.subTest(group=bad):
                proposal = {"field": "age", "regex": r"aged (\d{1,2})", "group": bad}
                err = self.mod.validate_proposal(proposal, ["aged 12"])
                self.assertIsInstance(err, str)
                self.assertTrue(err)

    def test_rejects_non_int_group_index(self):
        for bad in (1.5, "abc"):
            with self.subTest(group=bad):
                proposal = {"field": "age", "regex": r"aged (\d{1,2})", "group": bad}
                err = self.mod.validate_proposal(proposal, ["aged 12"])
                self.assertIsInstance(err, str)
                self.assertTrue(err)

    def test_rejects_zero_group_index(self):
        proposal = {"field": "age", "regex": r"aged (\d{1,2})", "group": 0}
        err = self.mod.validate_proposal(proposal, ["aged 12"])
        self.assertIsInstance(err, str)
        self.assertTrue(err)


if __name__ == "__main__":
    unittest.main()
