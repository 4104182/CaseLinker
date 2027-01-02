"""Targeted tests for require_agency_registry manifest validation."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock


def _load_module():
    path = Path(__file__).resolve().parents[1] / "src" / "processing" / "agency_grounding.py"
    spec = importlib.util.spec_from_file_location("agency_grounding_manifest_test", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    fake_pkg = types.ModuleType("caselinker")
    fake_res = types.ModuleType("caselinker.resources")
    fake_res.packaged_dir = lambda *a, **kw: Path("/nonexistent")  # type: ignore[attr-defined]
    stubs = {
        "caselinker": fake_pkg,
        "caselinker.resources": fake_res,
        "agency_grounding_manifest_test": mod,
    }
    with mock.patch.dict(sys.modules, stubs):
        spec.loader.exec_module(mod)
    return mod


class RequireAgencyRegistryManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mod = _load_module()

    def _write_manifest(self, d: Path, payload: object) -> None:
        (d / self.mod.MANIFEST_NAME).write_text(json.dumps(payload), encoding="utf-8")

    def test_valid_manifest_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            data = b"agency-data"
            (d / "sample.json").write_bytes(data)
            self._write_manifest(
                d,
                {
                    "files": {
                        "sample.json": {
                            "sha256": hashlib.sha256(data).hexdigest(),
                            "bytes": len(data),
                        }
                    }
                },
            )
            meta = self.mod.require_agency_registry(d)
            self.assertIn("files", meta)

    def test_non_dict_manifest_raises_registry_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            self._write_manifest(d, ["not", "an", "object"])
            with self.assertRaises(self.mod.AgencyRegistryError):
                self.mod.require_agency_registry(d)

    def test_non_dict_files_raises_registry_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            self._write_manifest(d, {"files": ["sample.json"]})
            with self.assertRaises(self.mod.AgencyRegistryError):
                self.mod.require_agency_registry(d)

    def test_non_dict_entry_raises_registry_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "sample.json").write_bytes(b"ok")
            self._write_manifest(d, {"files": {"sample.json": "bad-entry"}})
            with self.assertRaises(self.mod.AgencyRegistryError):
                self.mod.require_agency_registry(d)

    def test_bool_expected_bytes_raises_registry_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "sample.json").write_bytes(b"x")  # size 1 == True in Python
            self._write_manifest(d, {"files": {"sample.json": {"bytes": True}}})
            with self.assertRaises(self.mod.AgencyRegistryError):
                self.mod.require_agency_registry(d)


if __name__ == "__main__":
    unittest.main()
