"""Tests for LLMCache connection lifecycle and cleanup on init failure."""

from __future__ import annotations

import importlib.util
import sqlite3
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

_REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_llm_extraction():
    stubs = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.processing": types.ModuleType("caselinker.processing"),
        "caselinker.processing.field_assertions": types.ModuleType("caselinker.processing.field_assertions"),
        "caselinker.processing.field_assertions.span_gate": types.ModuleType(
            "caselinker.processing.field_assertions.span_gate"
        ),
    }
    spec = importlib.util.spec_from_file_location(
        "caselinker_llm_extraction", _REPO_ROOT / "src" / "processing" / "ml" / "llm_extraction.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


llm_extraction = _load_llm_extraction()


class _FailingInitConn:
    def __init__(self) -> None:
        self.closed = False

    def execute(self, _sql: str) -> None:
        raise sqlite3.OperationalError("disk I/O error")

    def close(self) -> None:
        self.closed = True


class TestLLMCacheLifecycle(unittest.TestCase):
    def test_init_closes_connection_when_schema_creation_fails(self) -> None:
        conn = _FailingInitConn()
        with mock.patch("sqlite3.connect", return_value=conn):
            with self.assertRaises(sqlite3.OperationalError):
                llm_extraction.LLMCache("/tmp/fake.db")
        self.assertTrue(conn.closed, "LLMCache.__init__ leaked SQLite connection on error")

    def test_context_manager_and_close_release_connection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "llm_cache.db")
            with llm_extraction.LLMCache(db) as cache:
                self.assertIsNone(cache.get("missing"))
            with self.assertRaises(sqlite3.ProgrammingError):
                cache.get("missing")


if __name__ == "__main__":
    unittest.main()
