"""Regression tests for span bounds and non-string guards in people_mask."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "processing"
    / "field_assertions"
    / "people_mask.py"
)


def _load_module():
    spec = importlib.util.spec_from_file_location("people_mask_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class PeopleMaskSpanBoundsTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def test_spans_in_normalized_clamps_negative_and_overflow_offsets(self):
        text = "John   Smith said"
        # Collapsed text: "John Smith said" (len 15)
        mapped = self.mod._spans_in_normalized(text, [[-5, 4], [7, 999]])
        self.assertEqual(mapped[0][0], 0)
        self.assertEqual(mapped[0][1], 4)
        self.assertEqual(mapped[1][1], len("John Smith said"))

    def test_spans_in_normalized_valid_mapping(self):
        text = "a   b"
        # mapping: 0->0, 1->1, 2->2, 3->2, 4->2, 5->3
        self.assertEqual(self.mod._spans_in_normalized(text, [[0, 1], [4, 5]]), [[0, 1], [2, 3]])

    def test_people_from_spans_ignores_negative_and_inverted_spans(self):
        full, surnames = self.mod._people_from_spans("John Smith", [[-5, -1], [5, 2], [0, 10]])
        self.assertEqual(full, {"John Smith"})
        self.assertEqual(surnames, {"Smith"})

    def test_redact_non_string_text_returns_empty(self):
        self.assertEqual(self.mod.redact(123, [[0, 2]]), "")
        self.assertEqual(self.mod.redact(None, [[0, 2]]), "")

    def test_redact_excerpt_non_string_inputs(self):
        self.assertEqual(self.mod.redact_excerpt(123, "John Smith", [[0, 10]]), "")
        self.assertEqual(self.mod.redact_excerpt("John Smith", 456, [[0, 10]]), "John Smith")

    def test_redact_valid_span(self):
        self.assertEqual(self.mod.redact("John Smith said hi", [[0, 10]]), "[PERSON] said hi")


if __name__ == "__main__":
    unittest.main()
