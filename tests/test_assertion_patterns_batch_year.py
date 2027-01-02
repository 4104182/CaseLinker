import ast
import re
import unittest
from pathlib import Path
from typing import List, Optional, Tuple


def _load_prior_matches():
    path = Path(__file__).resolve().parents[1] / "src" / "processing" / "pattern" / "assertion_patterns.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    wanted = {"_parse_batch_year", "_prior_matches"}
    body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
    mod = ast.Module(body=body, type_ignores=[])
    ast.fix_missing_locations(mod)

    never = re.compile(r"a^")

    class _StubAi:
        REGISTERED_SEX_OFFENDER_RE = never
        PREVIOUSLY_CONVICTED_SEX_OFFENDER_RE = never
        PRIOR_STATUS_RE = never
        PRIOR_SUPERVISION_RE = never
        PRIOR_CONVICTION_WORDING_RE = never
        DATED_CONVICTION_RE = re.compile(r"\b((?:19|20)\d\d)\s+conviction\b", re.I)

        @staticmethod
        def prior_match_excluded(_text, _start):
            return ""

    ns = {"List": List, "Optional": Optional, "Tuple": Tuple, "_ai": _StubAi()}
    exec(compile(mod, str(path), "exec"), ns)
    return ns["_prior_matches"]


class TestPriorMatchesBatchYear(unittest.TestCase):
    def setUp(self):
        self.prior_matches = _load_prior_matches()

    def test_bool_batch_year_ignored_instead_of_misclassifying(self):
        # Previously int(True) == 1, so every dated conviction was emitted as "this_case_year".
        self.assertEqual(self.prior_matches("a 2018 conviction", True), [])
        self.assertEqual(self.prior_matches("a 2018 conviction", False), [])

    def test_non_integer_string_batch_year_returns_empty_without_value_error(self):
        self.assertEqual(self.prior_matches("a 2018 conviction", "unknown"), [])
        self.assertEqual(self.prior_matches("a 2018 conviction", "2024-01"), [])

    def test_valid_int_and_numeric_string_batch_year(self):
        res_int = self.prior_matches("a 2018 conviction", 2024)
        self.assertEqual(len(res_int), 1)
        self.assertEqual(res_int[0][2:], ("prior_conviction", ""))

        res_str = self.prior_matches("a 2018 conviction", " 2024 ")
        self.assertEqual(len(res_str), 1)
        self.assertEqual(res_str[0][2:], ("prior_conviction", ""))

        res_same = self.prior_matches("a 2023 conviction", 2024)
        self.assertEqual(len(res_same), 1)
        self.assertEqual(res_same[0][2:], ("prior_conviction", "this_case_year"))


if __name__ == "__main__":
    unittest.main()
