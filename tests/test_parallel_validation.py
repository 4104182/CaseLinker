"""Validation tests for src/parallel.py worker calculation helpers."""

from __future__ import annotations

import os
import unittest
from unittest import mock

import src.parallel as parallel


class TestParallelValidation(unittest.TestCase):
    def test_default_workers_handles_invalid_gigabytes(self) -> None:
        baseline = parallel.default_workers(1.0)
        self.assertGreaterEqual(baseline, 1)
        for bad in (0.0, -2.5, float("nan"), float("inf"), float("-inf")):
            with self.subTest(gigabytes=bad):
                self.assertEqual(parallel.default_workers(bad), baseline)

    def test_ingest_workers_falls_back_on_invalid_env(self) -> None:
        expected = parallel.default_workers()
        for raw in ("", "   ", "0", "-3", "abc", "2.5", "nan", "inf"):
            with self.subTest(INGEST_WORKERS=raw):
                with mock.patch.dict(os.environ, {"INGEST_WORKERS": raw}, clear=False):
                    self.assertEqual(parallel.ingest_workers(), expected)

    def test_ingest_workers_accepts_positive_integer(self) -> None:
        with mock.patch.dict(os.environ, {"INGEST_WORKERS": " 4 "}, clear=False):
            self.assertEqual(parallel.ingest_workers(), 4)


if __name__ == "__main__":
    unittest.main()
