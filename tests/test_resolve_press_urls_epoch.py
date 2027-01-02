"""Targeted tests for _epoch_to_date guards in collector/resolve_press_urls.py."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from datetime import date
from pathlib import Path
from unittest import mock


def _load_module():
    path = Path(__file__).resolve().parents[1] / "collector" / "resolve_press_urls.py"
    fake_requests = types.ModuleType("requests")
    fake_requests.Session = object  # type: ignore[attr-defined]
    fake_bs4 = types.ModuleType("bs4")
    fake_bs4.BeautifulSoup = object  # type: ignore[attr-defined]
    fake_bs4.Comment = object  # type: ignore[attr-defined]
    fake_bs4.NavigableString = object  # type: ignore[attr-defined]

    spec = importlib.util.spec_from_file_location("resolve_press_urls_epoch_test", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    stubs = {
        "requests": fake_requests,
        "bs4": fake_bs4,
        "resolve_press_urls_epoch_test": mod,
    }
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


class EpochToDateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def test_valid_int_and_string_epochs(self) -> None:
        self.assertEqual(self.mod._epoch_to_date(1704067200), date(2024, 1, 1))
        self.assertEqual(self.mod._epoch_to_date("1704067200"), date(2024, 1, 1))

    def test_none_and_empty_return_none(self) -> None:
        self.assertIsNone(self.mod._epoch_to_date(None))
        self.assertIsNone(self.mod._epoch_to_date(""))

    def test_bool_returns_none(self) -> None:
        self.assertIsNone(self.mod._epoch_to_date(True))
        self.assertIsNone(self.mod._epoch_to_date(False))

    def test_overflow_epoch_returns_none(self) -> None:
        self.assertIsNone(self.mod._epoch_to_date(10**20))
        self.assertIsNone(self.mod._epoch_to_date("99999999999999999999"))

    def test_non_scalar_returns_none(self) -> None:
        self.assertIsNone(self.mod._epoch_to_date(["1704067200"]))
        self.assertIsNone(self.mod._epoch_to_date({"ts": 1704067200}))


if __name__ == "__main__":
    unittest.main()
