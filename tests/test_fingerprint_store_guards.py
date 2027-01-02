import importlib.util
import sqlite3
import sys
import types
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "src/storage/fingerprint_store.py"


def _load_fingerprint_store():
    fake_cl = types.ModuleType("caselinker")
    fake_proc = types.ModuleType("caselinker.processing")
    fake_fp = types.ModuleType("caselinker.processing.case_fingerprint")
    fake_fp.NORMALIZATION_VERSION = "fp-1"
    fake_fp.FingerprintIndex = object

    def _norm(text):
        if not isinstance(text, str):
            raise TypeError(f"expected str, got {type(text).__name__}")
        return " ".join(text.split()).lower()

    def _fp(text):
        return f"fp:{_norm(text)}"

    fake_fp.normalize_case_text = _norm
    fake_fp.fingerprint_case_text = _fp
    fake_proc.case_fingerprint = fake_fp
    fake_cl.processing = fake_proc

    keys = ("caselinker", "caselinker.processing", "caselinker.processing.case_fingerprint")
    saved = {k: sys.modules.get(k) for k in keys}
    sys.modules["caselinker"] = fake_cl
    sys.modules["caselinker.processing"] = fake_proc
    sys.modules["caselinker.processing.case_fingerprint"] = fake_fp
    try:
        spec = importlib.util.spec_from_file_location("_fp_store_under_test", _PATH)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


_MOD = _load_fingerprint_store()


class TestFingerprintStoreGuards(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.cur = self.conn.cursor()
        _MOD.apply_fingerprint_schema(self.cur, "sqlite")

    def tearDown(self):
        self.conn.close()

    def test_write_case_fingerprint_ignores_blank_or_non_string_fingerprint(self):
        _MOD.write_case_fingerprint(
            self.cur,
            {"id": "c1", "case_text": "hello world", "fingerprint": "   ", "normalization_version": "   "},
            "sqlite",
        )
        _MOD.write_case_fingerprint(
            self.cur,
            {"id": "c2", "case_text": "hello world", "fingerprint": 12345, "normalization_version": 99},
            "sqlite",
        )
        rows = _MOD.fingerprint_rows(self.cur)
        self.assertEqual(
            rows,
            [
                {"case_id": "c1", "fingerprint": "fp:hello world", "normalization_version": "fp-1"},
                {"case_id": "c2", "fingerprint": "fp:hello world", "normalization_version": "fp-1"},
            ],
        )

    def test_write_case_fingerprint_skips_when_text_and_fingerprint_blank(self):
        _MOD.write_case_fingerprint(
            self.cur,
            {"id": "c3", "case_text": "   ", "fingerprint": "   "},
            "sqlite",
        )
        self.assertEqual(_MOD.fingerprint_rows(self.cur), [])

    def test_report_fingerprints_handles_non_string_case_text(self):
        rep = _MOD.report_fingerprints(
            [
                {"id": "c1", "source": "s1", "case_text": "alpha"},
                {"id": "c2", "source": "s2", "case_text": 123},
                {"id": "c3", "source": "s3", "case_text": None},
            ]
        )
        self.assertEqual(rep["cases"], 3)
        self.assertEqual(rep["unique_fingerprints"], 2)
        self.assertEqual(rep["shared_case_count"], 2)


if __name__ == "__main__":
    unittest.main()
