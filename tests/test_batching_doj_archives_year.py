"""Targeted tests for _resolve_doj_archives_batch_year in src/processing/batching.py."""

from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path
from typing import Any, Dict, List


def _load_helpers():
    path = Path(__file__).resolve().parents[1] / "src" / "processing" / "batching.py"
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    wanted_names = {
        "_DOJ_ARCHIVES_MAX_PUBLICATION_YEAR",
        "_DOJ_USAO_ARCHIVES_MAX_PUBLICATION_YEAR",
        "_four_digit_years_in_string_bounded",
        "_resolve_doj_archives_batch_year",
    }
    body = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in wanted_names:
            body.append(node)
        elif isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id in wanted_names:
                    body.append(node)
                    break
    mod_ast = ast.Module(body=body, type_ignores=[])
    ns: Dict[str, Any] = {"re": re, "List": List}
    exec(compile(mod_ast, str(path), "exec"), ns)
    return ns["_resolve_doj_archives_batch_year"]


class ResolveDojArchivesBatchYearTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fn = staticmethod(_load_helpers())

    def test_valid_year_within_cap_preserved(self) -> None:
        self.assertEqual(self.fn("https://www.justice.gov/archive/opa/pr/a.htm", "2004"), "2004")
        self.assertEqual(self.fn("https://www.justice.gov/archive/usao/md/a.htm", "2010"), "2010")

    def test_unicode_superscript_does_not_crash(self) -> None:
        self.assertEqual(self.fn("https://www.justice.gov/archive/opa/pr/a.htm", "200²"), "2008")

    def test_short_or_out_of_era_digits_fall_back_to_url_or_cap(self) -> None:
        self.assertEqual(
            self.fn("https://www.justice.gov/archive/opa/pr/2003/a.htm", "5"),
            "2003",
        )
        self.assertEqual(
            self.fn("https://www.justice.gov/archive/opa/pr/a.htm", "5"),
            "2008",
        )
        self.assertEqual(
            self.fn("https://www.justice.gov/archive/opa/pr/2005/a.htm", "2024"),
            "2005",
        )


if __name__ == "__main__":
    unittest.main()
