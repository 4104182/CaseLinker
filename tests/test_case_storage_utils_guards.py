import importlib.util
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "src/storage/case_storage_utils.py"
_SPEC = importlib.util.spec_from_file_location("_case_storage_utils_under_test", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


class TestCaseStorageUtilsGuards(unittest.TestCase):
    def test_investigation_types_for_case_skips_non_strings(self):
        self.assertEqual(
            _MOD.investigation_types_for_case(
                {"investigation_types": ["  CyberTip  ", None, True, 123, {"a": 1}, "   "]}
            ),
            ["cybertip"],
        )
        self.assertEqual(
            _MOD.investigation_types_for_case({"investigation_types": [True, 42], "investigation_type": "Proactive"}),
            ["proactive"],
        )
        self.assertEqual(
            _MOD.investigation_types_for_case({"investigation_type": True}),
            [],
        )

    def test_hydrate_case_text_handles_whitespace_and_non_string_raw_text(self):
        d1 = {"case_text": "   ", "raw_data": '{"case_text": "real text"}'}
        _MOD.hydrate_case_text_from_raw_data(d1)
        self.assertEqual(d1["case_text"], "real text")

        d2 = {"case_text": "", "raw_data": {"case_text": 12345}}
        _MOD.hydrate_case_text_from_raw_data(d2)
        self.assertEqual(d2["case_text"], "")

        d3 = {"case_text": "existing", "raw_data": {"case_text": "other"}}
        _MOD.hydrate_case_text_from_raw_data(d3)
        self.assertEqual(d3["case_text"], "existing")


if __name__ == "__main__":
    unittest.main()
