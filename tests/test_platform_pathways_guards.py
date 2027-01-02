import importlib.util
import re
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "src/processing/pattern/platform_pathways.py"
_SPEC = importlib.util.spec_from_file_location("_platform_pathways_under_test", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


class TestPlatformPathwaysGuards(unittest.TestCase):
    def test_is_sentence_boundary_out_of_bounds_returns_false(self):
        self.assertFalse(_MOD._is_sentence_boundary("Hello.", -1))
        self.assertFalse(_MOD._is_sentence_boundary("Hello.", 6))
        self.assertFalse(_MOD._is_sentence_boundary("", 0))
        self.assertTrue(_MOD._is_sentence_boundary("Hello. Next", 5))
        self.assertFalse(_MOD._is_sentence_boundary("U.S. Attorney", 1))

    def test_sentence_bounds_clamps_negative_and_overflow_pos(self):
        text = "First. Second."
        self.assertEqual(_MOD._sentence_bounds(text, -5), (0, 6))
        self.assertEqual(_MOD._sentence_bounds(text, 999), (7, len(text)))
        self.assertEqual(_MOD._sentence_bounds("", 0), (0, 0))

    def test_blank_footers_handles_non_string_text(self):
        pat = re.compile(r"Follow us")
        self.assertEqual(_MOD._blank_footers(None, [pat]), "")
        self.assertEqual(_MOD._blank_footers(12345, [pat]), "")
        self.assertEqual(_MOD._blank_footers(["Follow us"], [pat]), "")
        self.assertEqual(_MOD._blank_footers("Hi Follow us", [pat]), "Hi          ")


if __name__ == "__main__":
    unittest.main()
