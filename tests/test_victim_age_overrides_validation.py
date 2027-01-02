"""Tests for strict type validation in src/processing/victim_age_overrides.py."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "src" / "processing" / "victim_age_overrides.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("victim_age_overrides_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class TestVictimAgeOverridesValidation(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def _load_payload(self, payload):
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "overrides.json"
            p.write_text(json.dumps(payload, allow_nan=False), encoding="utf-8")
            with mock.patch.dict(os.environ, {"VICTIM_AGE_OVERRIDES_PATH": str(p)}):
                return self.mod.load_victim_age_overrides(reload=True)

    def test_valid_override_loads(self):
        out = self._load_payload([{"case_id": "c1", "age": 12, "decision": "keep"}])
        self.assertEqual(out, {("c1", 12): "keep"})

    def test_rejects_bool_age(self):
        for bad in (True, False):
            with self.subTest(age=bad):
                with self.assertRaises(ValueError):
                    self._load_payload([{"case_id": "c1", "age": bad, "decision": "keep"}])

    def test_rejects_float_age(self):
        with self.assertRaises(ValueError):
            self._load_payload([{"case_id": "c1", "age": 10.9, "decision": "drop"}])

    def test_rejects_non_string_decision_with_value_error(self):
        for bad in (123, ["keep"], {"d": "keep"}):
            with self.subTest(decision=bad):
                with self.assertRaises(ValueError):
                    self._load_payload([{"case_id": "c1", "age": 10, "decision": bad}])


if __name__ == "__main__":
    unittest.main()
