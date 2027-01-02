"""Regression tests for mismatched_inputs() in run/platform_affordance_evidence_freshness.py."""

from __future__ import annotations

import unittest

import run.platform_affordance_evidence_freshness as freshness


class TestEvidenceFreshnessMismatchedInputs(unittest.TestCase):
    def test_non_mapping_code_versions_does_not_crash(self) -> None:
        meta = {
            "corpus_case_count": 10,
            "extraction_run_fingerprint": "abc",
            "platform_pairs_sha256": "def",
            "code_versions": "corrupt",
        }
        live = {
            "case_count": 10,
            "extraction_run_fingerprint": "abc",
            "platform_pairs_sha256": "def",
            "code_versions": {"a.py": "123"},
        }
        self.assertEqual(freshness.mismatched_inputs(meta, live), ["code_versions"])

    def test_list_code_versions_does_not_crash(self) -> None:
        meta = {"code_versions": ["a.py"]}
        live = {"code_versions": {"a.py": "123"}}
        self.assertIn("code_versions", freshness.mismatched_inputs(meta, live))


if __name__ == "__main__":
    unittest.main()
