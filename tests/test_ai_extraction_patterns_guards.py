import importlib.util
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "src/processing/pattern/ai_extraction_patterns.py"
_SPEC = importlib.util.spec_from_file_location("_ai_ext_under_test", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


class TestAiExtractionPatternsGuards(unittest.TestCase):
    def test_prior_match_excluded_out_of_bounds_and_non_string(self):
        # Negative start previously sliced text[0:-1], matching "no " near start of text!
        text = "He had no prior convictions. registered sex offender"
        self.assertEqual(_MOD.prior_match_excluded(text, -1), "")
        self.assertEqual(_MOD.prior_match_excluded(text, len(text) + 10), "")
        self.assertEqual(_MOD.prior_match_excluded(None, 0), "")
        self.assertEqual(_MOD.prior_match_excluded(123, 0), "")

    def test_sentence_start_clamps_bounds(self):
        text = "First. Second sentence."
        self.assertEqual(_MOD._sentence_start(text, -5), 0)
        self.assertEqual(_MOD._sentence_start(text, 9999), 7)
        self.assertEqual(_MOD._sentence_start("", 10), 0)

    def test_prior_match_excluded_valid_match_preserved(self):
        text = "He had no prior conviction history."
        start = text.index("prior conviction")
        self.assertEqual(_MOD.prior_match_excluded(text, start), "negated_or_hypothetical")


if __name__ == "__main__":
    unittest.main()
