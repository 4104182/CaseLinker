"""Tests for safe JSON list parsing of prosecution_outcome charges in case_storage_base.py."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "src" / "storage" / "case_storage_base.py"


def _load_module():
    storage = types.ModuleType("caselinker.storage")
    storage.document_store = types.ModuleType("caselinker.storage.document_store")
    storage.document_store._rows = lambda cursor: [{"id": "c1", "raw_data": "{}", "extracted_features": "{}"}]
    storage.document_store.read_press_links = lambda cursor, case_id, dialect: []

    def _stub_mod(name, **attrs):
        m = types.ModuleType(name)
        for k, v in attrs.items():
            setattr(m, k, v)
        return m

    noop = lambda *a, **kw: None
    mods = {
        "caselinker": types.ModuleType("caselinker"),
        "caselinker.storage": storage,
        "caselinker.storage.document_store": storage.document_store,
        "caselinker.storage.assertion_store": _stub_mod(
            "caselinker.storage.assertion_store",
            apply_assertion_schema=noop,
            count_assertion_feature_values=noop,
            latest_run_id=noop,
            load_assertions=noop,
            read_case_assertions=noop,
            read_disagreements=noop,
            write_case_assertions=noop,
            write_resolutions=noop,
        ),
        "caselinker.storage.case_storage_utils": _stub_mod(
            "caselinker.storage.case_storage_utils",
            CaseIdCollision=type("CaseIdCollision", (Exception,), {}),
            dumps_json_safe=noop,
            hydrate_case_text_from_raw_data=lambda c: c,
            merge_extracted_feature_fields=lambda c: c,
            slim_extracted_features_for_storage=noop,
        ),
        "caselinker.storage.fingerprint_store": _stub_mod(
            "caselinker.storage.fingerprint_store",
            apply_fingerprint_schema=noop,
            backfill_fingerprints=noop,
            fingerprint_rows=noop,
            load_fingerprint_index=noop,
            source_file_from_raw=noop,
            write_case_fingerprint=noop,
        ),
        "caselinker.storage.provenance": _stub_mod(
            "caselinker.storage.provenance",
            insert_extraction_run=noop,
            latest_version_id_for_url=noop,
            load_provenance_sidecar=noop,
            new_run_id=noop,
            persist_models=noop,
            persist_sidecar_rows=noop,
            utcnow=noop,
        ),
    }
    with mock.patch.dict(sys.modules, mods):
        spec = importlib.util.spec_from_file_location("case_storage_base_mod", MODULE_PATH)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module


class TestCaseStorageChargesParse(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def _make_storage(self, charges_value):
        class _FakeConn:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def cursor(self):
                return types.SimpleNamespace(
                    execute=lambda *a, **kw: None,
                    fetchone=lambda: None,
                    fetchall=lambda: [],
                    close=lambda: None,
                )

        class _FakeStorage(self.mod.CaseStorageBase):
            dialect = self.mod.Dialect(
                name="sqlite",
                placeholder="?",
                counted_key="INTEGER PRIMARY KEY AUTOINCREMENT",
                detail_key="case_id TEXT NOT NULL",
                detail_reference="FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE",
                apply_provenance_schema=lambda conn: None,
                add_source_url_column=lambda conn: None,
            )
            db_path = "fake.db"

            def _database_missing(self):
                return False

            def _connection(self):
                return _FakeConn()

            def _read_details(self, cursor, case_ids):
                return {
                    "victim_demographics": {},
                    "perpetrator_demographics": {},
                    "prosecution_outcomes": {
                        "c1": [{"case_id": "c1", "status": "charged", "charges": charges_value, "sentences": "[]"}]
                    },
                }

        return _FakeStorage()

    def test_get_case_survives_malformed_charges_json(self):
        storage = self._make_storage("{not valid json")
        with contextlib.redirect_stdout(io.StringIO()):
            case = storage.get_case("c1")
        self.assertIsNotNone(case)
        self.assertEqual(case["prosecution_outcome"]["charges"], [])

    def test_get_case_normalizes_non_list_charges_json(self):
        storage = self._make_storage('{"not": "a list"}')
        with contextlib.redirect_stdout(io.StringIO()):
            case = storage.get_case("c1")
        self.assertIsNotNone(case)
        self.assertEqual(case["prosecution_outcome"]["charges"], [])

    def test_get_case_preserves_valid_charges_list(self):
        storage = self._make_storage('["count 1"]')
        case = storage.get_case("c1")
        self.assertIsNotNone(case)
        self.assertEqual(case["prosecution_outcome"]["charges"], ["count 1"])


if __name__ == "__main__":
    unittest.main()
