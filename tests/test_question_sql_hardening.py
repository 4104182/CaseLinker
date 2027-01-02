"""Security and syntax-balance tests for run/question_sql.py."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

RUN_DIR = Path(__file__).resolve().parents[1] / "run"
if str(RUN_DIR) not in sys.path:
    sys.path.insert(0, str(RUN_DIR))

import question_sql  # noqa: E402


class TestQuestionSqlHardening(unittest.TestCase):
    def test_rejects_stacked_queries_via_semicolon(self):
        with self.assertRaises(ValueError):
            question_sql.check("SELECT id FROM cases; SELECT id FROM cases")

    def test_allows_single_trailing_semicolon(self):
        question_sql.check("SELECT id FROM cases;")

    def test_rejects_line_and_block_comments(self):
        for sql in (
            "SELECT id FROM cases -- trailing comment",
            "SELECT id FROM cases /* comment */",
        ):
            with self.subTest(sql=sql):
                with self.assertRaises(ValueError):
                    question_sql.check(sql)

    def test_allows_comment_markers_inside_string_literal(self):
        question_sql.check("SELECT id FROM cases WHERE notes = 'a -- b /* c */'")

    def test_rejects_unbalanced_parentheses(self):
        for sql in (
            "SELECT id FROM cases) FROM cases",
            "SELECT COUNT(id FROM cases",
        ):
            with self.subTest(sql=sql):
                with self.assertRaises(ValueError):
                    question_sql.check(sql)


if __name__ == "__main__":
    unittest.main()
