"""Regression tests for SpendCap validation in collector/pacer/cases2records.py."""
from __future__ import annotations

import sys
import types
import unittest

try:
    from caselinker.collector.pacer.cases2records import SpendCap
except ModuleNotFoundError:
    import collector.http_policy as _hp
    import collector.pacer.pacer_cost as _pc

    _stubs: list[str] = []
    for _name in (
        "requests",
        "caselinker",
        "caselinker.collector",
        "caselinker.collector.pacer",
        "caselinker.collector.http_policy",
        "caselinker.collector.pacer.pacer_cost",
        "caselinker.collector.pacer.recap_limits",
    ):
        if _name not in sys.modules:
            sys.modules[_name] = types.ModuleType(_name)
            _stubs.append(_name)
    sys.modules["caselinker.collector.http_policy"] = _hp
    sys.modules["caselinker.collector.pacer.pacer_cost"] = _pc
    import collector.pacer.recap_limits as _rl

    sys.modules["caselinker.collector.pacer.recap_limits"] = _rl
    try:
        from collector.pacer.cases2records import SpendCap
    finally:
        for _name in _stubs:
            sys.modules.pop(_name, None)


class TestSpendCapValidation(unittest.TestCase):
    def test_init_rejects_nonfinite_negative_and_bool(self) -> None:
        for bad in (float("nan"), float("inf"), float("-inf"), -1.0, True, False):
            with self.subTest(max_spend=bad):
                with self.assertRaises(ValueError):
                    SpendCap(bad)

    def test_allows_rejects_nonfinite_negative_and_bool(self) -> None:
        cap = SpendCap(5.0)
        for bad in (float("nan"), float("inf"), float("-inf"), -1.0, True, False):
            with self.subTest(estimate=bad):
                self.assertFalse(cap.allows(bad))
        self.assertTrue(cap.allows(5.0))
        self.assertFalse(cap.allows(5.01))

    def test_commit_rejects_nonfinite_negative_and_bool(self) -> None:
        cap = SpendCap(10.0)
        cap.commit(2.5)
        for bad in (float("nan"), float("inf"), float("-inf"), -1.0, True, False):
            with self.subTest(amount=bad):
                with self.assertRaises(ValueError):
                    cap.commit(bad)
        self.assertEqual(cap.spent, 2.5)


if __name__ == "__main__":
    unittest.main()
