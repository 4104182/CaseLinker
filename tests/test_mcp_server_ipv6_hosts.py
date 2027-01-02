"""Tests that configure_mcp_deployment preserves brackets around IPv6 hosts."""

from __future__ import annotations

import ast
import logging
import os
import types
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "caselinker_mcp" / "server.py"


def _load_configure_fn():
    source = MODULE_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(MODULE_PATH))
    func_node = next(
        n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "configure_mcp_deployment"
    )
    mod_ast = ast.Module(body=[func_node], type_ignores=[])
    ns = {
        "os": os,
        "urlparse": urlparse,
        "logger": logging.getLogger("test_mcp_server"),
        "_mcp_transport_security": None,
        "_truthy_env": lambda name: os.getenv(name, "").strip().lower() in {"1", "true", "yes"},
        "_public_base_url": lambda: os.getenv("TEST_PUBLIC_BASE_URL"),
        "TransportSecuritySettings": lambda **kw: types.SimpleNamespace(**kw),
    }
    exec(compile(mod_ast, str(MODULE_PATH), "exec"), ns)
    return ns["configure_mcp_deployment"]


class TestMcpServerIpv6Hosts(unittest.TestCase):
    def setUp(self):
        self.fn = _load_configure_fn()

    def test_ipv6_with_port_preserves_brackets(self):
        env = {
            "MCP_DISABLE_DNS_REBINDING": "",
            "MCP_ALLOWED_HOSTS": "",
            "MCP_ALLOWED_ORIGINS": "",
            "TEST_PUBLIC_BASE_URL": "http://[::1]:8001",
        }
        with mock.patch.dict(os.environ, env, clear=False):
            cfg = self.fn()
        self.assertEqual(cfg.allowed_hosts, ["[::1]", "[::1]:*"])
        self.assertEqual(cfg.allowed_origins, ["http://[::1]:8001", "http://[::1]:*"])

    def test_ipv6_without_port_preserves_brackets(self):
        env = {
            "MCP_DISABLE_DNS_REBINDING": "",
            "MCP_ALLOWED_HOSTS": "",
            "MCP_ALLOWED_ORIGINS": "",
            "TEST_PUBLIC_BASE_URL": "https://[2001:db8::1]",
        }
        with mock.patch.dict(os.environ, env, clear=False):
            cfg = self.fn()
        self.assertEqual(cfg.allowed_hosts, ["[2001:db8::1]", "[2001:db8::1]:*"])
        self.assertEqual(cfg.allowed_origins, ["https://[2001:db8::1]", "https://[2001:db8::1]:*"])

    def test_dns_host_unchanged(self):
        env = {
            "MCP_DISABLE_DNS_REBINDING": "",
            "MCP_ALLOWED_HOSTS": "",
            "MCP_ALLOWED_ORIGINS": "",
            "TEST_PUBLIC_BASE_URL": "https://caselinker.example.org:8443",
        }
        with mock.patch.dict(os.environ, env, clear=False):
            cfg = self.fn()
        self.assertEqual(cfg.allowed_hosts, ["caselinker.example.org", "caselinker.example.org:*"])
        self.assertEqual(
            cfg.allowed_origins,
            ["https://caselinker.example.org:8443", "https://caselinker.example.org:*"],
        )


if __name__ == "__main__":
    unittest.main()
