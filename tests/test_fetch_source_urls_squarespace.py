"""Targeted tests for collect_squarespace_general_search_urls JSON guards."""

from __future__ import annotations

import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path
from unittest import mock


def _load_module():
    path = Path(__file__).resolve().parents[1] / "collector" / "fetch_source_urls.py"
    fake_requests = types.ModuleType("requests")
    fake_requests.Session = object  # type: ignore[attr-defined]
    fake_bs4 = types.ModuleType("bs4")
    fake_bs4.BeautifulSoup = object  # type: ignore[attr-defined]

    spec = importlib.util.spec_from_file_location("fetch_source_urls_sqs_test", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    stubs = {
        "requests": fake_requests,
        "bs4": fake_bs4,
        "fetch_source_urls_sqs_test": mod,
    }
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


class CollectSquarespaceGeneralSearchUrlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def _run(self, responses: list[tuple[str, int]]) -> list[str]:
        it = iter(responses)

        def _fake_fetch(_url: str, _timeout: int, *, verify: bool = True):
            return next(it)

        with mock.patch.object(self.mod, "fetch", side_effect=_fake_fetch), mock.patch.object(
            self.mod.time, "sleep"
        ):
            return self.mod.collect_squarespace_general_search_urls(
                "https://example.org/search?q=case",
                timeout=5,
                verify=True,
                delay=0.0,
                path_prefix="/news/",
                exclude_substrings=[],
                require_any_substrings=[],
                https_only=True,
            )

    def test_non_dict_json_list_stops_cleanly(self) -> None:
        self.assertEqual(self._run([("[]", 200)]), [])

    def test_non_dict_json_null_stops_cleanly(self) -> None:
        self.assertEqual(self._run([("null", 200)]), [])

    def test_bool_total_count_does_not_stop_pagination_early(self) -> None:
        page0 = json.dumps({"items": [{"itemUrl": "/news/first"}], "totalCount": True})
        page1 = json.dumps({"items": [{"itemUrl": "/news/second"}], "totalCount": 2})
        urls = self._run([(page0, 200), (page1, 200)])
        self.assertEqual(
            urls,
            ["https://example.org/news/first", "https://example.org/news/second"],
        )

    def test_service_error_stops_cleanly(self) -> None:
        page0 = json.dumps({"serviceError": "boom", "items": [{"itemUrl": "/news/ignored"}]})
        self.assertEqual(self._run([(page0, 200)]), [])

    def test_valid_pagination_stops_at_total_count(self) -> None:
        page0 = json.dumps({"items": [{"itemUrl": "/news/one"}], "totalCount": 2})
        page1 = json.dumps({"items": [{"itemUrl": "/news/two"}], "totalCount": 2})
        urls = self._run([(page0, 200), (page1, 200)])
        self.assertEqual(
            urls,
            ["https://example.org/news/one", "https://example.org/news/two"],
        )


if __name__ == "__main__":
    unittest.main()
