"""Regression tests for review_queue item guards in assertion_store."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sqlite3
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "src" / "storage" / "assertion_store.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("assertion_store_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class AssertionStoreReviewGuardsTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()
        self.conn = sqlite3.connect(":memory:")
        self.cur = self.conn.cursor()
        self.mod.apply_assertion_schema(self.cur, dialect="sqlite")

    def tearDown(self):
        self.conn.close()

    def test_write_resolutions_handles_non_dict_review_item_without_crash(self):
        resolutions = {
            "victim_age": {
                "rule_set_version": "r1",
                "status": "needs_review",
                "winning_assertion_ids": [],
                "review": ["ambiguous age mention"],
            }
        }
        self.mod.write_resolutions(
            self.cur,
            case_id="c1",
            run_id="run1",
            resolutions=resolutions,
            dialect="sqlite",
        )
        rows = self.cur.execute("SELECT reason, detail_json, status FROM review_queue").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "review")
        self.assertEqual(rows[0][2], "open")

    def test_write_resolutions_handles_none_reason_without_not_null_error(self):
        resolutions = {
            "victim_age": {
                "rule_set_version": "r1",
                "status": "needs_review",
                "winning_assertion_ids": [],
                "review": [{"reason": None, "span": [0, 2], "value": 14}],
            }
        }
        self.mod.write_resolutions(
            self.cur,
            case_id="c2",
            run_id="run1",
            resolutions=resolutions,
            dialect="sqlite",
        )
        rows = self.cur.execute("SELECT reason FROM review_queue WHERE case_id = 'c2'").fetchall()
        self.assertEqual(rows, [("review",)])

    def test_write_resolutions_deduplicates_existing_non_dict_open_review_item(self):
        self.cur.execute(
            "INSERT INTO review_queue (run_id, case_id, field, rule_set_version, reason, detail_json) "
            "VALUES ('run1', 'c3', 'victim_age', 'r1', 'review', '\"ambiguous\"')"
        )
        self.mod.write_resolutions(
            self.cur,
            case_id="c3",
            run_id="run2",
            resolutions={
                "victim_age": {
                    "rule_set_version": "r1",
                    "status": "needs_review",
                    "winning_assertion_ids": [],
                    "review": ["ambiguous"],
                }
            },
            dialect="sqlite",
        )
        count = self.cur.execute(
            "SELECT COUNT(*) FROM review_queue WHERE case_id = 'c3' AND status = 'open'"
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_write_resolutions_preserves_explicit_reason_and_closes_stale(self):
        self.mod.write_resolutions(
            self.cur,
            case_id="c4",
            run_id="run1",
            resolutions={
                "victim_age": {
                    "rule_set_version": "r1",
                    "status": "needs_review",
                    "winning_assertion_ids": [],
                    "review": [{"reason": "conflict", "span": [1, 3], "value": 12}],
                }
            },
            dialect="sqlite",
        )
        self.mod.write_resolutions(
            self.cur,
            case_id="c4",
            run_id="run2",
            resolutions={
                "victim_age": {
                    "rule_set_version": "r1",
                    "status": "resolved",
                    "winning_assertion_ids": [],
                    "review": [],
                }
            },
            dialect="sqlite",
        )
        rows = self.cur.execute("SELECT reason, status FROM review_queue WHERE case_id = 'c4'").fetchall()
        self.assertEqual(rows, [("conflict", "closed")])


if __name__ == "__main__":
    unittest.main()
