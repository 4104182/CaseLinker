import importlib.util
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "src/processing/pattern/perpetrator_admissions.py"
_SPEC = importlib.util.spec_from_file_location("_perp_adm_under_test", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


class TestPerpetratorAdmissionsGuards(unittest.TestCase):
    def test_antecedent_is_perp_guards_negative_pos_and_non_string(self):
        # Negative pos previously sliced text[0:-1], matching "defendant" near the start.
        text = "The defendant spoke. Later the detective arrived."
        self.assertFalse(_MOD._antecedent_is_perp(text, -1, {"Smith"}))
        self.assertFalse(_MOD._antecedent_is_perp(None, 0, {"Smith"}))
        self.assertFalse(_MOD._antecedent_is_perp(123, 5, {"Smith"}))

    def test_antecedent_is_perp_valid_match_preserved(self):
        text = "The defendant later said he downloaded the files."
        pos = text.index("he downloaded")
        self.assertTrue(_MOD._antecedent_is_perp(text, pos, set()))

    def test_mostly_male_and_classify_themes_guard_non_string(self):
        self.assertFalse(_MOD._mostly_male(None))
        self.assertFalse(_MOD._mostly_male(123))
        self.assertTrue(_MOD._mostly_male("He told his attorney he would admit his guilt."))
        self.assertEqual(_MOD._classify_themes(None), ["other"])
        self.assertEqual(_MOD._classify_themes(123), ["other"])
        self.assertIn("tech_use", _MOD._classify_themes("used snapchat to chat"))


if __name__ == "__main__":
    unittest.main()
