"""Regression tests for non-string key guards in caselinker_mcp.client."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import sys
import types
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "caselinker_mcp" / "client.py"


def _load_module():
    prev_httpx = sys.modules.get("httpx")
    if prev_httpx is None:
        stub_httpx = types.ModuleType("httpx")
        stub_httpx.HTTPStatusError = Exception
        stub_httpx.AsyncClient = object
        sys.modules["httpx"] = stub_httpx
    try:
        spec = importlib.util.spec_from_file_location("caselinker_mcp_client_under_test", MODULE_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(module)
        return module
    finally:
        if prev_httpx is None:
            sys.modules.pop("httpx", None)


class McpClientKeyGuardsTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()
        self.prev_env = os.environ.get("CASELINKER_KEY")
        os.environ.pop("CASELINKER_KEY", None)

    def tearDown(self):
        if self.prev_env is None:
            os.environ.pop("CASELINKER_KEY", None)
        else:
            os.environ["CASELINKER_KEY"] = self.prev_env

    def test_bind_and_effective_valid_key(self):
        token = self.mod.bind_request_caselinker_key("  secret-key  ")
        try:
            self.assertEqual(self.mod.effective_caselinker_key(), "secret-key")
        finally:
            self.mod.reset_request_caselinker_key(token)
        self.assertEqual(self.mod.effective_caselinker_key(), "")

    def test_bind_non_string_key_clears_request_key(self):
        for bad in (123, ["k"], {"k": "v"}, True, None, "   "):
            with self.subTest(bad=bad):
                token = self.mod.bind_request_caselinker_key(bad)
                try:
                    self.assertEqual(self.mod.effective_caselinker_key(), "")
                finally:
                    self.mod.reset_request_caselinker_key(token)

    def test_effective_handles_non_string_contextvar_and_falls_back_to_env(self):
        os.environ["CASELINKER_KEY"] = "  env-key  "
        token = self.mod._request_caselinker_key.set(12345)
        try:
            self.assertEqual(self.mod.effective_caselinker_key(), "env-key")
        finally:
            self.mod.reset_request_caselinker_key(token)


if __name__ == "__main__":
    unittest.main()
