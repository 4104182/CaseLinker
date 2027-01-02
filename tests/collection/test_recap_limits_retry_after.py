"""Regression tests for Retry-After validation in RecapLimiter.refused()."""
from __future__ import annotations

import math
import sys
import types
import unittest

try:
    from caselinker.collector.pacer.recap_limits import RecapLimiter
except ModuleNotFoundError:
    import collector.http_policy as _hp

    _pkg = sys.modules.setdefault("caselinker", types.ModuleType("caselinker"))
    _pkg_c = sys.modules.setdefault("caselinker.collector", types.ModuleType("caselinker.collector"))
    sys.modules.setdefault("caselinker.collector.http_policy", _hp)
    from collector.pacer.recap_limits import RecapLimiter


class TestRecapLimitsRetryAfter(unittest.TestCase):
    def test_nonfinite_negative_and_bool_retry_after_fallback_to_60s(self) -> None:
        for bad in ("nan", "inf", "-inf", "-100", -5, True, False, None, "abc"):
            with self.subTest(retry_after=bad):
                lim = RecapLimiter(token="test", clock=lambda: 100.0, sleep=lambda _s: None)
                lim.refused(bad)
                self.assertTrue(math.isfinite(lim._refused_until))
                self.assertEqual(lim._refused_until, 161.0)

    def test_valid_retry_after_is_preserved(self) -> None:
        lim = RecapLimiter(token="test", clock=lambda: 100.0, sleep=lambda _s: None)
        lim.refused("30")
        self.assertEqual(lim._refused_until, 131.0)
        lim.refused(0)
        self.assertEqual(lim._refused_until, 131.0)


if __name__ == "__main__":
    unittest.main()
