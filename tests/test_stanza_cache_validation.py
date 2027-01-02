"""Tests that StanzaCache.get rejects damaged rows with invalid offsets or types."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SPEC = importlib.util.spec_from_file_location(
    "caselinker_stanza_cache", _REPO_ROOT / "src" / "processing" / "ml" / "stanza_cache.py"
)
assert _SPEC and _SPEC.loader
stanza_cache = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(stanza_cache)


class TestStanzaCacheValidation(unittest.TestCase):
    def test_get_skips_rows_with_invalid_offsets_or_types(self) -> None:
        text = "Alice met Bob"
        bad_payloads = [
            '[["PERSON", true, 5]]',
            '[["PERSON", 0, false]]',
            '[["PERSON", -5, 5]]',
            '[["PERSON", 5, 2]]',
            '[["PERSON", 0, 999]]',
            '[[123, 0, 5]]',
            '"not-a-list"',
        ]
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "cache.db")
            cache = stanza_cache.StanzaCache(db, "en-1.0")
            try:
                key = cache._key(text)
                for payload in bad_payloads:
                    with self.subTest(payload=payload):
                        cache._conn.execute("INSERT OR REPLACE INTO stanza_cache VALUES (?, ?)", (key, payload))
                        cache._conn.commit()
                        self.assertEqual(cache.get([text]), {})

                cache.put({text: [SimpleNamespace(type="PERSON", start_char=0, end_char=5)]})
                got = cache.get([text])
                self.assertEqual(len(got[text]), 1)
                self.assertEqual(got[text][0].text, "Alice")
            finally:
                cache.close()


if __name__ == "__main__":
    unittest.main()
