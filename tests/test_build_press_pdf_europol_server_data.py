"""Targeted tests for _extract_europol_server_data guards in collector/build_press_pdf.py."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import types
import unittest
from datetime import date
from pathlib import Path
from unittest import mock


def _load_module():
    path = Path(__file__).resolve().parents[1] / "collector" / "build_press_pdf.py"
    fake_requests = types.ModuleType("requests")
    fake_requests.Session = object  # type: ignore[attr-defined]

    fake_bs4 = types.ModuleType("bs4")

    class _FakeSoup:
        def __init__(self, html: str, parser: str = "html.parser") -> None:
            self._html = html

        def get_text(self, sep: str = "", strip: bool = False) -> str:
            text = re.sub(r"<[^>]+>", sep, self._html)
            return text.strip() if strip else text

    fake_bs4.BeautifulSoup = _FakeSoup  # type: ignore[attr-defined]

    rl = types.ModuleType("reportlab")
    rl_lib = types.ModuleType("reportlab.lib")
    rl_lib.colors = types.SimpleNamespace(HexColor=lambda v: v)  # type: ignore[attr-defined]
    rl_pagesizes = types.ModuleType("reportlab.lib.pagesizes")
    rl_pagesizes.LETTER = (612, 792)  # type: ignore[attr-defined]
    rl_styles = types.ModuleType("reportlab.lib.styles")
    rl_styles.getSampleStyleSheet = lambda: {"Heading1": None, "Normal": None}  # type: ignore[attr-defined]
    rl_styles.ParagraphStyle = lambda *a, **kw: None  # type: ignore[attr-defined]
    rl_units = types.ModuleType("reportlab.lib.units")
    rl_units.inch = 72  # type: ignore[attr-defined]
    rl_platypus = types.ModuleType("reportlab.platypus")
    rl_platypus.HRFlowable = object  # type: ignore[attr-defined]
    rl_platypus.Paragraph = object  # type: ignore[attr-defined]
    rl_platypus.SimpleDocTemplate = object  # type: ignore[attr-defined]

    stubs = {
        "requests": fake_requests,
        "bs4": fake_bs4,
        "reportlab": rl,
        "reportlab.lib": rl_lib,
        "reportlab.lib.pagesizes": rl_pagesizes,
        "reportlab.lib.styles": rl_styles,
        "reportlab.lib.units": rl_units,
        "reportlab.platypus": rl_platypus,
        "pypdf": types.SimpleNamespace(PdfReader=object, PdfWriter=object),
        "pdfplumber": types.SimpleNamespace(open=None),
    }

    spec = importlib.util.spec_from_file_location("build_press_pdf_europol_test", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    stubs["build_press_pdf_europol_test"] = mod
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


def _wrap_html(payload: object) -> str:
    return f"<html><script>window.SERVER_DATA={json.dumps(payload)};</script></html>"


class ExtractEuropolServerDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()
        cls.url = "https://www.europol.europa.eu/media-press/newsroom/news/sample-article"
        cls.body = "<p>" + ("Operation update with sufficient body text. " * 20) + "</p>"

    def test_valid_payload_extracts_article_and_date(self) -> None:
        payload = {
            "NodeLoader": {
                "node": {
                    "title": "Sample Release",
                    "body": self.body,
                    "published": 1704067200,  # 2024-01-01T00:00:00Z
                }
            }
        }
        result = self.mod._extract_europol_server_data(_wrap_html(payload), self.url)
        self.assertIsNotNone(result)
        title, _byline, body, pub = result
        self.assertEqual(title, "Sample Release")
        self.assertIn("Operation update", body)
        self.assertEqual(pub, date(2024, 1, 1))

    def test_non_dict_node_loader_returns_none(self) -> None:
        html = _wrap_html({"NodeLoader": ["unexpected"]})
        self.assertIsNone(self.mod._extract_europol_server_data(html, self.url))

    def test_non_dict_node_returns_none(self) -> None:
        html = _wrap_html({"NodeLoader": {"node": "not-a-dict"}})
        self.assertIsNone(self.mod._extract_europol_server_data(html, self.url))

    def test_bool_published_timestamp_is_ignored(self) -> None:
        payload = {"NodeLoader": {"node": {"title": "Sample Release", "body": self.body, "published": True}}}
        result = self.mod._extract_europol_server_data(_wrap_html(payload), self.url)
        self.assertIsNotNone(result)
        self.assertIsNone(result[3])

    def test_out_of_range_published_timestamp_is_ignored(self) -> None:
        payload = {"NodeLoader": {"node": {"title": "Sample Release", "body": self.body, "published": 1e20}}}
        result = self.mod._extract_europol_server_data(_wrap_html(payload), self.url)
        self.assertIsNotNone(result)
        self.assertIsNone(result[3])

    def test_non_europol_url_returns_none(self) -> None:
        payload = {"NodeLoader": {"node": {"title": "Sample Release", "body": self.body, "published": 1704067200}}}
        self.assertIsNone(self.mod._extract_europol_server_data(_wrap_html(payload), "https://example.org/news"))


if __name__ == "__main__":
    unittest.main()
