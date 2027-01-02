"""Tests that run/sparql_rebuild_lock refuses symlink lock files in /tmp."""

from __future__ import annotations

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SPEC = importlib.util.spec_from_file_location(
    "caselinker_sparql_rebuild_lock", _REPO_ROOT / "run" / "sparql_rebuild_lock.py"
)
assert _SPEC and _SPEC.loader
rebuild_lock = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(rebuild_lock)


class TestSparqlRebuildLockSecurity(unittest.TestCase):
    def test_acquire_refuses_symlink_without_overwriting_target(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "victim.txt"
            target.write_text("KEEP_ME", encoding="utf-8")
            link = Path(tmp) / "rebuild.lock"
            link.symlink_to(target)

            with mock.patch.dict(os.environ, {"SPARQL_REBUILD_LOCK": str(link)}):
                with mock.patch.object(rebuild_lock, "_redis_set_flag"):
                    with self.assertRaises(OSError):
                        rebuild_lock.acquire_rebuild_lock()
                with mock.patch.object(rebuild_lock, "_redis_flag_set", return_value=False):
                    self.assertFalse(rebuild_lock.rebuild_in_progress())

            self.assertEqual(target.read_text(encoding="utf-8"), "KEEP_ME")

    def test_acquire_and_release_regular_lock_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "rebuild.lock"
            with mock.patch.dict(os.environ, {"SPARQL_REBUILD_LOCK": str(lock)}):
                with mock.patch.object(rebuild_lock, "_redis_set_flag"), mock.patch.object(
                    rebuild_lock, "_redis_clear_flag"
                ), mock.patch.object(rebuild_lock, "_redis_flag_set", return_value=False):
                    self.assertFalse(rebuild_lock.rebuild_in_progress())
                    acquired = rebuild_lock.acquire_rebuild_lock()
                    self.assertEqual(acquired, lock)
                    self.assertTrue(rebuild_lock.rebuild_in_progress())
                    self.assertEqual(lock.stat().st_mode & 0o777, 0o600)
                    rebuild_lock.release_rebuild_lock()
                    self.assertFalse(rebuild_lock.rebuild_in_progress())


if __name__ == "__main__":
    unittest.main()
