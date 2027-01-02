"""Tests that source_url_gate.article_url_key preserves brackets around IPv6 hosts."""

from __future__ import annotations

import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "src" / "processing" / "source_url_gate.py"


def _load_gate():
    prov = types.ModuleType("caselinker.storage.provenance")
    prov.canonicalize_url = lambda url: url.strip()
    prov.resolve_case_source_url = lambda case: case.get("source_url")
    mods = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.storage": types.ModuleType("caselinker.storage"),
        "caselinker.storage.provenance": prov,
    }
    with mock.patch.dict(sys.modules, mods):
        spec = importlib.util.spec_from_file_location("source_url_gate_under_test", MODULE_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module


class TestSourceUrlGateIpv6(unittest.TestCase):
    def setUp(self):
        self.mod = _load_gate()

    def test_preserves_brackets_for_ipv6_with_nondefault_port(self):
        self.assertEqual(
            self.mod.article_url_key("http://[::1]:8080/article/1"),
            "http://[::1]:8080/article/1",
        )

    def test_preserves_brackets_for_ipv6_with_default_port(self):
        self.assertEqual(
            self.mod.article_url_key("https://[2001:db8::1]:443/article/1"),
            "https://[2001:db8::1]/article/1",
        )

    def test_strips_www_and_default_port_for_dns_host(self):
        self.assertEqual(
            self.mod.article_url_key("https://www.example.com:443/article/1"),
            "https://example.com/article/1",
        )


if __name__ == "__main__":
    unittest.main()
