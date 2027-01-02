"""Regression tests for CASELINKER_API_URL fallback in caselinker_mcp.command."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import sys
import types
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "caselinker_mcp" / "command.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("caselinker_mcp_command_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class McpCommandApiUrlTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()
        self.prev_env = os.environ.get("CASELINKER_API_URL")
        self.stub_client = types.ModuleType("caselinker_mcp.client")
        self.stub_client.BASE_URL = ""
        self.prev_pkg = sys.modules.get("caselinker_mcp")
        self.prev_client = sys.modules.get("caselinker_mcp.client")
        stub_pkg = types.ModuleType("caselinker_mcp")
        stub_pkg.client = self.stub_client
        sys.modules["caselinker_mcp"] = stub_pkg
        sys.modules["caselinker_mcp.client"] = self.stub_client

    def tearDown(self):
        if self.prev_env is None:
            os.environ.pop("CASELINKER_API_URL", None)
        else:
            os.environ["CASELINKER_API_URL"] = self.prev_env
        if self.prev_pkg is None:
            sys.modules.pop("caselinker_mcp", None)
        else:
            sys.modules["caselinker_mcp"] = self.prev_pkg
        if self.prev_client is None:
            sys.modules.pop("caselinker_mcp.client", None)
        else:
            sys.modules["caselinker_mcp.client"] = self.prev_client

    def test_unset_uses_local_default(self):
        os.environ.pop("CASELINKER_API_URL", None)
        url = self.mod.apply_local_default()
        self.assertEqual(url, self.mod.LOCAL_API)
        self.assertEqual(self.stub_client.BASE_URL, self.mod.LOCAL_API)

    def test_blank_or_whitespace_env_falls_back_to_local_default(self):
        for bad in ("", "   ", "\t\n"):
            with self.subTest(bad=bad):
                os.environ["CASELINKER_API_URL"] = bad
                url = self.mod.apply_local_default()
                self.assertEqual(url, self.mod.LOCAL_API)
                self.assertEqual(self.stub_client.BASE_URL, self.mod.LOCAL_API)
                self.assertEqual(os.environ["CASELINKER_API_URL"], self.mod.LOCAL_API)

    def test_explicit_url_is_trimmed_and_preserved(self):
        os.environ["CASELINKER_API_URL"] = "  https://example.org/api///  "
        url = self.mod.apply_local_default()
        self.assertEqual(url, "https://example.org/api")
        self.assertEqual(self.stub_client.BASE_URL, "https://example.org/api")


if __name__ == "__main__":
    unittest.main()
