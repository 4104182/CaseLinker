"""Hardening tests for caselinker_mcp/proposal_runner.py."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import caselinker_mcp.proposal_runner as proposal_runner


class TestProposalRunnerHardening(unittest.TestCase):
    def test_load_raises_import_error_when_spec_unavailable(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "not_a_python_module.txt"
            bad.write_text("hello", encoding="utf-8")
            with self.assertRaises(ImportError):
                proposal_runner._load("bad_mod", bad)

    def test_digest_handles_nonfinite_floats(self) -> None:
        d_nan = proposal_runner._digest({"confidence": float("nan"), "items": [float("inf"), float("-inf"), 0.5]})
        d_none = proposal_runner._digest({"confidence": None, "items": [None, None, 0.5]})
        self.assertEqual(d_nan, d_none)

    def test_main_sanitizes_nonfinite_output_and_closes_wire(self) -> None:
        payload = json.dumps({"mode": "rule", "root": ".", "docs": []})
        closed = {"value": False}
        buf = io.StringIO()

        class FakeWire:
            def write(self, s: str) -> int:
                return buf.write(s)

            def flush(self) -> None:
                buf.flush()

            def __enter__(self) -> "FakeWire":
                return self

            def __exit__(self, *_args: object) -> None:
                closed["value"] = True

            def close(self) -> None:
                closed["value"] = True

        def fake_run(_root: Path, _payload: dict) -> dict:
            return {"candidates": [{"confidence": float("nan"), "score": float("inf")}], "errors": []}

        with (
            mock.patch.object(proposal_runner.sys, "stdin", io.StringIO(payload)),
            mock.patch.object(proposal_runner.os, "dup", return_value=99),
            mock.patch.object(proposal_runner.os, "dup2"),
            mock.patch.object(proposal_runner.os, "fdopen", return_value=FakeWire()),
            mock.patch.object(proposal_runner, "_rule_candidates", side_effect=fake_run),
        ):
            rc = proposal_runner.main()

        self.assertEqual(rc, 0)
        self.assertTrue(closed["value"])
        self.assertEqual(
            json.loads(buf.getvalue()),
            {"candidates": [{"confidence": None, "score": None}], "errors": []},
        )


if __name__ == "__main__":
    unittest.main()
