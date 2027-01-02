"""Regression tests for cost validation in collector/pacer/pacer_cost.py."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from collector.pacer.pacer_cost import (
    append_cost_rows,
    estimate_pacer_pdf_cost,
    estimate_transcript_pacer_cost,
    format_row,
)


class TestPacerCostValidation(unittest.TestCase):
    def test_format_row_rejects_nonfinite_negative_and_bool(self) -> None:
        for bad in (float("nan"), float("inf"), float("-inf"), -0.10, True, False):
            with self.subTest(cost=bad):
                with self.assertRaises(ValueError):
                    format_row("c1", "1:20-cr-00001", "doc", bad)

    def test_append_cost_rows_ignores_nonfinite_existing_values_in_total(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "pacer_cost.csv"
            csv_path.write_text(
                "ICAC\n"
                "case id, docket, action, cost\n"
                "c0, 1:20-cr-00000, bad, nan\n"
                "c1, 1:20-cr-00001, bad, inf\n"
                "c2, 1:20-cr-00002, good, 1.50\n"
                ", , TOTAL, 1.50\n",
                encoding="utf-8",
            )
            append_cost_rows([("c3", "1:20-cr-00003", "good", 2.00)], csv_path=csv_path)
            lines = csv_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[-1], ", , TOTAL, 3.50")

    def test_estimate_transcript_cost_rejects_bool(self) -> None:
        self.assertIsNone(estimate_transcript_pacer_cost(True))
        self.assertIsNone(estimate_transcript_pacer_cost(False))
        self.assertEqual(estimate_transcript_pacer_cost(10), 1.0)

    def test_estimate_pdf_cost_rejects_bool(self) -> None:
        self.assertEqual(estimate_pacer_pdf_cost(True), 3.00)
        self.assertEqual(estimate_pacer_pdf_cost(10), 1.00)


if __name__ == "__main__":
    unittest.main()
