import ast
import re
import unittest
from pathlib import Path
from typing import List


def _load_merge_processing_helper():
    source_path = Path(__file__).resolve().parents[1] / "src" / "processing" / "merge_processing.py"
    tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
    cls_node = next(
        n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "MergeProcessing"
    )
    selected = []
    for stmt in cls_node.body:
        if isinstance(stmt, ast.Assign):
            targets = [t.id for t in stmt.targets if isinstance(t, ast.Name)]
            if any(t in {"_BARE_STATE_AGENCY_NAMES", "_AGENCY_FRAGMENT_DROP"} for t in targets):
                selected.append(stmt)
        elif isinstance(stmt, ast.FunctionDef) and stmt.name == "_dedupe_agency_fragments":
            selected.append(stmt)
    mini_cls = ast.ClassDef(
        name="MergeProcessing",
        bases=[],
        keywords=[],
        body=selected,
        decorator_list=[],
    )
    mod = ast.Module(body=[mini_cls], type_ignores=[])
    ast.fix_missing_locations(mod)
    ns = {"List": List, "re": re}
    exec(compile(mod, str(source_path), "exec"), ns)
    return ns["MergeProcessing"]()


class TestDedupeAgencyFragments(unittest.TestCase):
    def setUp(self):
        self.mp = _load_merge_processing_helper()

    def test_drops_none_and_blank_without_type_error(self):
        self.assertEqual(
            self.mp._dedupe_agency_fragments([None, "", "   ", "FBI", "fbi"]),
            ["FBI"],
        )

    def test_handles_non_string_items_without_type_error(self):
        self.assertEqual(
            self.mp._dedupe_agency_fragments([123, None, "Homeland Security Investigations"]),
            ["123", "Homeland Security Investigations"],
        )

    def test_handles_none_agencies_collection(self):
        self.assertEqual(self.mp._dedupe_agency_fragments(None), [])

    def test_handles_empty_list(self):
        self.assertEqual(self.mp._dedupe_agency_fragments([]), [])

    def test_drops_bare_state_and_fragment_labels(self):
        self.assertEqual(
            self.mp._dedupe_agency_fragments([
                "California",
                "DOJ",
                "tor Task Force",
                "Police Department",
                "Investigation",
                "Los Angeles Police Department",
            ]),
            ["Los Angeles Police Department"],
        )

    def test_deduplicates_case_insensitively_and_sorts(self):
        self.assertEqual(
            self.mp._dedupe_agency_fragments(["NCMEC", "fbi", "FBI", "HSI"]),
            ["HSI", "NCMEC", "fbi"],
        )


if __name__ == "__main__":
    unittest.main()
