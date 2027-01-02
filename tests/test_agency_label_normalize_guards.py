import sys
import types
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC_DIR = _REPO_ROOT / "src"
if "caselinker" not in sys.modules:
    pkg = types.ModuleType("caselinker")
    pkg.__path__ = [str(_SRC_DIR)]
    sys.modules["caselinker"] = pkg

from caselinker.processing.agency_label_normalize import (
    agency_variant_key,
    collapse_double_apostrophes,
    dedupe_generic_state_police,
    drop_non_le_agencies,
    split_merge_glued_agencies,
)


class AgencyLabelNormalizeGuardsTest(unittest.TestCase):
    def test_valid_agency_labels_still_normalize(self) -> None:
        self.assertEqual(
            collapse_double_apostrophes("Sheriff''s  Office"),
            "Sheriff's Office",
        )
        self.assertEqual(
            split_merge_glued_agencies("Sheriff's Office Springfield Police Department"),
            ["Sheriff's Office", "Springfield Police Department"],
        )
        self.assertEqual(
            dedupe_generic_state_police(["State Police", "Ohio State Police"]),
            ["Ohio State Police"],
        )
        self.assertEqual(
            drop_non_le_agencies(["Rahab Ministries", "Akron Police Department"]),
            ["Akron Police Department"],
        )
        self.assertEqual(
            agency_variant_key("The Boston PD"),
            "boston police department",
        )

    def test_collapse_double_apostrophes_guards_non_strings(self) -> None:
        for bad in (None, 123, True, ["FBI"], {"name": "FBI"}):
            with self.subTest(bad=bad):
                self.assertEqual(collapse_double_apostrophes(bad), "")  # type: ignore[arg-type]

    def test_split_merge_glued_agencies_guards_non_strings(self) -> None:
        for bad in (None, 123, True, ["FBI"], {"name": "FBI"}):
            with self.subTest(bad=bad):
                self.assertEqual(split_merge_glued_agencies(bad), [])  # type: ignore[arg-type]

    def test_dedupe_generic_state_police_guards_unhashable_items(self) -> None:
        items = [{"raw": "x"}, ["nested"], "State Police", "Ohio State Police"]
        self.assertEqual(
            dedupe_generic_state_police(items),  # type: ignore[arg-type]
            [{"raw": "x"}, ["nested"], "Ohio State Police"],
        )

    def test_drop_non_le_agencies_guards_non_string_items(self) -> None:
        items = [None, 123, ["x"], "Rahab Ministries", "Akron Police Department"]
        self.assertEqual(
            drop_non_le_agencies(items),  # type: ignore[arg-type]
            [None, 123, ["x"], "Akron Police Department"],
        )

    def test_agency_variant_key_guards_non_strings(self) -> None:
        for bad in (None, 123, True, ["FBI"], {"name": "FBI"}):
            with self.subTest(bad=bad):
                self.assertEqual(agency_variant_key(bad), "")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
