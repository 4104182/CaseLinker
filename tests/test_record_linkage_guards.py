import importlib.util
import sys
import types
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "caselinker_mcp/record_linkage.py"


def _load_record_linkage():
    calls = []
    fake_cl = types.ModuleType("caselinker")
    fake_linkage = types.ModuleType("caselinker.linkage")
    fake_engine = types.ModuleType("caselinker.linkage.engine")
    fake_engine.PRECISION = 0.99

    def _fake_links_for_case(case_id, *, db_path=None, limit=20):
        calls.append((case_id, db_path, limit))
        return {"case_id": case_id, "db_path": db_path, "limit": limit}

    fake_engine.links_for_case = _fake_links_for_case
    fake_linkage.engine = fake_engine
    fake_cl.linkage = fake_linkage

    saved = {
        k: sys.modules.get(k)
        for k in ("caselinker", "caselinker.linkage", "caselinker.linkage.engine")
    }
    sys.modules["caselinker"] = fake_cl
    sys.modules["caselinker.linkage"] = fake_linkage
    sys.modules["caselinker.linkage.engine"] = fake_engine
    try:
        spec = importlib.util.spec_from_file_location("_record_linkage_under_test", _PATH)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod, calls
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


_MOD, _CALLS = _load_record_linkage()


class TestRecordLinkageGuards(unittest.TestCase):
    def setUp(self):
        _CALLS.clear()

    def test_valid_case_id_and_db_path(self):
        res = _MOD.record_links("  case-1  ", limit=5, db_path="/tmp/test.db")
        self.assertEqual(res["case_id"], "case-1")
        self.assertEqual(res["db_path"], Path("/tmp/test.db"))
        self.assertEqual(res["limit"], 5)

    def test_blank_db_path_treated_as_none(self):
        res = _MOD.record_links("case-1", db_path="   ")
        self.assertIsNone(res["db_path"])

    def test_non_string_and_blank_case_id_return_error(self):
        for bad in (None, "", "   ", 123, True, ["case-1"]):
            with self.subTest(bad=bad):
                res = _MOD.record_links(bad)
                self.assertEqual(res["error"], "case_id is required")
                self.assertFalse(res["write"])
                self.assertEqual(res["tool_kind"], "READ")
                self.assertEqual(res["precision"], 0.99)
        self.assertEqual(_CALLS, [])


if __name__ == "__main__":
    unittest.main()
