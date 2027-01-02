import importlib.util
import unittest
from pathlib import Path


def _load_districts_module():
    path = Path(__file__).resolve().parents[1] / "src" / "linkage" / "districts.py"
    spec = importlib.util.spec_from_file_location("caselinker_districts_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestDistrictFromCourtId(unittest.TestCase):
    def setUp(self):
        self.districts = _load_districts_module()

    def test_lowercase_valid_ids(self):
        self.assertEqual(self.districts.district_from_court_id("flmd"), "Middle District of Florida")
        self.assertEqual(self.districts.district_from_court_id("mdd"), "District of Maryland")
        self.assertEqual(self.districts.district_from_court_id("dcd"), "District of Columbia")

    def test_uppercase_and_whitespace_normalized(self):
        self.assertEqual(self.districts.district_from_court_id("FLMD"), "Middle District of Florida")
        self.assertEqual(self.districts.district_from_court_id("  MdD  "), "District of Maryland")

    def test_none_and_non_string_return_none(self):
        self.assertIsNone(self.districts.district_from_court_id(None))
        self.assertIsNone(self.districts.district_from_court_id(123))

    def test_empty_short_or_invalid_return_none(self):
        self.assertIsNone(self.districts.district_from_court_id(""))
        self.assertIsNone(self.districts.district_from_court_id("fl"))
        self.assertIsNone(self.districts.district_from_court_id("xxd"))
        self.assertIsNone(self.districts.district_from_court_id("flcd"))  # no Central District of Florida


if __name__ == "__main__":
    unittest.main()
