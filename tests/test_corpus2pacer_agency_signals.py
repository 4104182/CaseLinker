"""Targeted tests for _agency_signals word-boundary matching in corpus2pacer.py."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


def _load_module():
    path = Path(__file__).resolve().parents[1] / "collector" / "pacer" / "corpus2pacer.py"
    spec = importlib.util.spec_from_file_location("corpus2pacer_agency_test", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    fake_pkg = types.ModuleType("caselinker")
    fake_storage_pkg = types.ModuleType("caselinker.storage")
    fake_storage = types.ModuleType("caselinker.storage.storage")
    fake_storage.CaseStorage = object  # type: ignore[attr-defined]
    stubs = {
        "caselinker": fake_pkg,
        "caselinker.storage": fake_storage_pkg,
        "caselinker.storage.storage": fake_storage,
        "corpus2pacer_agency_test": mod,
    }
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


class AgencySignalsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def test_police_and_office_do_not_match_ice(self) -> None:
        self.assertEqual(self.mod._agency_signals("metro police department"), [])
        self.assertEqual(self.mod._agency_signals("county prosecutor's office"), [])

    def test_exact_ice_still_matches(self) -> None:
        self.assertIn("agency:ice", self.mod._agency_signals("ice | local sheriff"))
        self.assertIn("agency:ice", self.mod._agency_signals("u.s. ice-hsi task force"))

    def test_other_federal_agencies_still_match(self) -> None:
        self.assertIn("agency:fbi", self.mod._agency_signals("fbi field office"))
        self.assertIn(
            "agency:u.s. attorney",
            self.mod._agency_signals("u.s. attorney's office"),
        )


if __name__ == "__main__":
    unittest.main()
