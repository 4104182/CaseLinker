"""Tests that run/oxigraph_wake rejects non-finite/non-positive retry and budget values."""

from __future__ import annotations

import asyncio
import importlib.util
import math
import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

_REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_oxigraph_wake():
    spec = importlib.util.spec_from_file_location(
        "caselinker_oxigraph_wake_test", _REPO_ROOT / "run" / "oxigraph_wake.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestOxigraphWakeValidation(unittest.TestCase):
    def test_invalid_env_values_fall_back_to_safe_defaults(self) -> None:
        for bad_retry, bad_after in (
            ("nan", "0"),
            ("inf", "-5"),
            ("-1", "abc"),
            ("0", "1"),
            ("abc", "1"),
        ):
            with self.subTest(bad_retry=bad_retry, bad_after=bad_after):
                with mock.patch.dict(
                    os.environ,
                    {"OXIGRAPH_WAKE_RETRY_S": bad_retry, "OXIGRAPH_WAKE_RETRY_AFTER_S": bad_after},
                ):
                    mod = _load_oxigraph_wake()
                    self.assertTrue(math.isfinite(mod.WAKE_RETRY_S) and mod.WAKE_RETRY_S > 0)
                    self.assertIsInstance(mod.WAKE_RETRY_AFTER_S, int)
                    self.assertGreater(mod.WAKE_RETRY_AFTER_S, 0)

    def test_warm_until_ready_terminates_on_nonfinite_gap_and_budget(self) -> None:
        mod = _load_oxigraph_wake()
        sleeps: list[float] = []

        async def _call():
            return SimpleNamespace(status_code=503)

        async def _sleep(seconds: float) -> None:
            sleeps.append(seconds)
            if len(sleeps) > 20:
                raise RuntimeError("infinite loop detected")

        out = asyncio.run(
            mod.warm_until_ready(
                _call,
                sleep=_sleep,
                budget_s=float("nan"),
                gap_s=float("nan"),
                clock=lambda: 0.0,
            )
        )
        self.assertEqual(out["status"], "waking")
        self.assertEqual(sleeps, [])


if __name__ == "__main__":
    unittest.main()
