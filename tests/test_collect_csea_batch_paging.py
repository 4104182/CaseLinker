"""Targeted tests for _is_more_listing in collector/collect_csea_batch.py."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


def _load_module():
    path = Path(__file__).resolve().parents[1] / "collector" / "collect_csea_batch.py"
    fake_requests = types.ModuleType("requests")
    fake_requests.Response = object  # type: ignore[attr-defined]
    fake_bs4 = types.ModuleType("bs4")
    fake_bs4.BeautifulSoup = object  # type: ignore[attr-defined]
    fake_filter = types.ModuleType("collector.case_release_filter")
    fake_filter.classify_release = lambda *a, **kw: "drop"  # type: ignore[attr-defined]
    fake_policy = types.ModuleType("collector.http_policy")
    fake_policy.BlockedHost = Exception  # type: ignore[attr-defined]
    fake_policy.RobotsDenied = Exception  # type: ignore[attr-defined]
    fake_policy.HostPolicy = lambda *a, **kw: None  # type: ignore[attr-defined]

    spec = importlib.util.spec_from_file_location("collect_csea_batch_paging_test", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    stubs = {
        "requests": fake_requests,
        "bs4": fake_bs4,
        "collector.case_release_filter": fake_filter,
        "collector.http_policy": fake_policy,
        "collect_csea_batch_paging_test": mod,
    }
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


class IsMoreListingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()
        cls.start = "https://nbi.gov.ph/press_releases/"

    def test_valid_page_and_start_query_accepted(self) -> None:
        self.assertTrue(
            self.mod._is_more_listing("https://nbi.gov.ph/press_releases/page/2/", self.start)
        )
        self.assertTrue(
            self.mod._is_more_listing("https://nbi.gov.ph/press_releases/?start=20", self.start)
        )

    def test_sibling_prefix_is_rejected(self) -> None:
        self.assertFalse(
            self.mod._is_more_listing(
                "https://nbi.gov.ph/press_releases_archive/page/2/", self.start
            )
        )

    def test_unrelated_start_substring_and_fragment_rejected(self) -> None:
        self.assertFalse(
            self.mod._is_more_listing(
                "https://nbi.gov.ph/press_releases/article?restart=1", self.start
            )
        )
        self.assertFalse(
            self.mod._is_more_listing(
                "https://nbi.gov.ph/press_releases/article#start=2", self.start
            )
        )

    def test_different_host_is_rejected(self) -> None:
        self.assertFalse(
            self.mod._is_more_listing("https://evil.example/press_releases/page/2/", self.start)
        )


if __name__ == "__main__":
    unittest.main()
