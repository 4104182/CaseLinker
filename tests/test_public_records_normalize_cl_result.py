import ast
import unittest
from pathlib import Path
from typing import Any


def _load_normalize_cl_result():
    path = Path(__file__).resolve().parents[1] / "caselinker_mcp" / "public_records.py"
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    wanted_names = {"COURTLISTENER_STORAGE"}
    wanted_funcs = {"_cl_page_url", "_cl_storage_url", "_normalize_cl_result"}
    body = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if any(t in wanted_names for t in targets):
                body.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in wanted_funcs:
            body.append(node)
    mod = ast.Module(body=body, type_ignores=[])
    ast.fix_missing_locations(mod)
    ns: dict[str, Any] = {"Any": Any}
    exec(compile(mod, str(path), "exec"), ns)
    return ns["_normalize_cl_result"]


class TestNormalizeClResult(unittest.TestCase):
    def setUp(self):
        self.norm = _load_normalize_cl_result()

    def test_relative_url_without_leading_slash_gets_separator(self):
        res = self.norm(
            {
                "absolute_url": "docket/12345/us-v-doe/",
                "recap_documents": [
                    {
                        "id": 1,
                        "is_available": True,
                        "absolute_url": "docket/12345/1/us-v-doe/",
                        "filepath_local": "/recap/gov.uscourts.flmd.1/doc.pdf",
                    }
                ],
            },
            search_type="r",
        )
        self.assertEqual(res["absolute_url"], "https://www.courtlistener.com/docket/12345/us-v-doe/")
        doc = res["free_nested_documents"][0]
        self.assertEqual(doc["page_url"], "https://www.courtlistener.com/docket/12345/1/us-v-doe/")
        self.assertEqual(
            doc["download_url"],
            "https://storage.courtlistener.com/recap/gov.uscourts.flmd.1/doc.pdf",
        )

    def test_top_level_filepath_strips_leading_slash(self):
        res = self.norm(
            {
                "id": 99,
                "is_available": True,
                "filepath_local": "/recap/gov.uscourts.mdd.2/filing.pdf",
            },
            search_type="rd",
        )
        self.assertEqual(
            res["download_url"],
            "https://storage.courtlistener.com/recap/gov.uscourts.mdd.2/filing.pdf",
        )

    def test_rejects_protocol_relative_and_non_http_schemes(self):
        res = self.norm(
            {
                "absolute_url": "//evil.example/docket",
                "recap_documents": [
                    {
                        "id": 2,
                        "is_available": True,
                        "absolute_url": "javascript:alert(1)",
                    }
                ],
            },
            search_type="r",
        )
        self.assertEqual(res["absolute_url"], "")
        self.assertIsNone(res["free_nested_documents"][0]["page_url"])

    def test_preserves_valid_https_and_leading_slash_paths(self):
        res = self.norm(
            {
                "absolute_url": "/docket/55/case/",
                "recap_documents": [
                    {
                        "id": 3,
                        "is_available": True,
                        "absolute_url": "https://www.courtlistener.com/docket/55/3/case/",
                        "filepath_local": "recap/gov.uscourts.ca.1/doc.pdf",
                    }
                ],
            },
            search_type="r",
        )
        self.assertEqual(res["absolute_url"], "https://www.courtlistener.com/docket/55/case/")
        doc = res["free_nested_documents"][0]
        self.assertEqual(doc["page_url"], "https://www.courtlistener.com/docket/55/3/case/")
        self.assertEqual(
            doc["download_url"],
            "https://storage.courtlistener.com/recap/gov.uscourts.ca.1/doc.pdf",
        )


if __name__ == "__main__":
    unittest.main()
