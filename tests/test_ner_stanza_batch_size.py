"""Tests for STANZA_NER_BATCH_SIZE validation in src/processing/ml/ner_extraction.py."""

from __future__ import annotations

import importlib.util
import os
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "src" / "processing" / "ml" / "ner_extraction.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("ner_extraction_mod", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class TestNerStanzaBatchSize(unittest.TestCase):
    def setUp(self):
        self.mod = _load_module()

    def _make_extractor(self):
        with mock.patch("warnings.warn"):
            return self.mod.NERExtractor(backend="spacy", nlp_model=None)

    def test_invalid_env_falls_back_to_default(self):
        for raw in ("", "   ", "not-an-int"):
            with self.subTest(raw=raw):
                with mock.patch.dict(os.environ, {"STANZA_NER_BATCH_SIZE": raw}):
                    ext = self._make_extractor()
                self.assertEqual(ext._stanza_batch_size, 128)

    def test_nonpositive_env_falls_back_to_default(self):
        for raw in ("0", "-1", "-50"):
            with self.subTest(raw=raw):
                with mock.patch.dict(os.environ, {"STANZA_NER_BATCH_SIZE": raw}):
                    ext = self._make_extractor()
                self.assertEqual(ext._stanza_batch_size, 128)

    def test_valid_positive_env_is_respected(self):
        with mock.patch.dict(os.environ, {"STANZA_NER_BATCH_SIZE": "64"}):
            ext = self._make_extractor()
        self.assertEqual(ext._stanza_batch_size, 64)


if __name__ == "__main__":
    unittest.main()
