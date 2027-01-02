import importlib.util
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "caselinker_mcp/tag_categories.py"
_SPEC = importlib.util.spec_from_file_location("_tag_categories_under_test", _PATH)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)


class TestTagCategoriesGuards(unittest.TestCase):
    def tearDown(self):
        _MOD.clear_live_tag_categories()

    def test_resolve_tags_single_string_not_split_into_chars(self):
        self.assertEqual(
            _MOD.resolve_tags("sextortion"),
            [{"tag": "sextortion", "category": "case_topics"}],
        )

    def test_ingest_unique_tags_skips_non_string_entries(self):
        live = _MOD.ingest_unique_tags(
            {"case_topics": ["csam", None, 123, True, {"bad": 1}, ["x"]]}
        )
        self.assertEqual(live, {"csam": "case_topics"})

    def test_infer_tag_category_rejects_non_string(self):
        for bad in (None, 123, ["csam"]):
            with self.subTest(bad=bad):
                with self.assertRaises(_MOD.UnknownTagError):
                    _MOD.infer_tag_category(bad)

    def test_resolve_tags_list_still_works_and_fails_closed(self):
        self.assertEqual(
            _MOD.resolve_tags(["cybertipline", "snapchat"]),
            [
                {"tag": "cybertip", "category": "investigation_type"},
                {"tag": "snapchat", "category": "platforms_used"},
            ],
        )
        with self.assertRaises(_MOD.UnknownTagError):
            _MOD.resolve_tags(["sextortion", "not_a_real_tag_xyz"])


if __name__ == "__main__":
    unittest.main()
