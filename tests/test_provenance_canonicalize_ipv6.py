"""Tests that provenance.canonicalize_url preserves brackets around IPv6 hosts."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "src" / "storage" / "provenance.py"


def _load_provenance():
    spec = importlib.util.spec_from_file_location("provenance_mod_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class TestProvenanceCanonicalizeIpv6(unittest.TestCase):
    def setUp(self):
        self.mod = _load_provenance()

    def test_preserves_brackets_for_ipv6_with_nondefault_port(self):
        self.assertEqual(
            self.mod.canonicalize_url("http://[::1]:8080/case/1/?utm_source=x"),
            "http://[::1]:8080/case/1",
        )

    def test_preserves_brackets_for_ipv6_with_default_port(self):
        self.assertEqual(
            self.mod.canonicalize_url("https://[2001:DB8::1]:443/article/"),
            "https://[2001:db8::1]/article",
        )

    def test_preserves_normal_ipv4_and_dns_hosts(self):
        self.assertEqual(
            self.mod.canonicalize_url("HTTPS://Example.COM:443/path/?b=2&a=1"),
            "https://example.com/path?a=1&b=2",
        )
        self.assertEqual(
            self.mod.canonicalize_url("http://127.0.0.1:8000/status"),
            "http://127.0.0.1:8000/status",
        )


if __name__ == "__main__":
    unittest.main()
