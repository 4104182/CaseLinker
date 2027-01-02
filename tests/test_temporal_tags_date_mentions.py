import ast
import datetime
import re
import unittest
from pathlib import Path
from typing import Dict, List, Optional


def _load_date_mentions():
    path = Path(__file__).resolve().parents[1] / "src" / "processing" / "pattern" / "temporal_tags.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    wanted_assigns = {"_MONTHS", "_MONTH_ABBR", "_MONTH_RE", "_DATE_RES", "_STATUTE_NAME_BEFORE"}
    wanted_funcs = {"_month_num", "date_mentions"}
    body = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if any(t in wanted_assigns for t in targets):
                body.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in wanted_funcs:
            body.append(node)
    mod = ast.Module(body=body, type_ignores=[])
    ast.fix_missing_locations(mod)
    ns = {"re": re, "datetime": datetime, "Dict": Dict, "List": List, "Optional": Optional}
    exec(compile(mod, str(path), "exec"), ns)
    return ns["date_mentions"]


class TestTemporalTagsDateMentions(unittest.TestCase):
    def setUp(self):
        self.date_mentions = _load_date_mentions()

    def test_rejects_impossible_iso_dates(self):
        self.assertEqual(self.date_mentions("filed on 2024-99-99 and 2024-02-31"), [])
        self.assertEqual(self.date_mentions("non-leap 2023-02-29"), [])

    def test_rejects_impossible_mdy_dates(self):
        self.assertEqual(self.date_mentions("February 30, 2024 and April 31, 2024"), [])
        self.assertEqual(self.date_mentions("February 29, 2023"), [])

    def test_accepts_valid_leap_and_regular_dates(self):
        res = self.date_mentions("On February 29, 2024 and 2024-03-15, also in 2022.")
        self.assertEqual([d["value"] for d in res], ["2024-02-29", "2024-03-15", "2022"])


if __name__ == "__main__":
    unittest.main()
