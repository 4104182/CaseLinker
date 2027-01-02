"""Regression tests for scoping URL fragment preservation to Source: lines."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INGEST = ROOT / "src" / "ingestion"
if str(INGEST) not in sys.path:
    sys.path.insert(0, str(INGEST))

import international_text as it  # noqa: E402


class InternationalTextUrlFragmentTests(unittest.TestCase):
    def test_single_word_body_lines_are_translated(self):
        sample = (
            "Resumo\n"
            "Publication date: 2026-09-01\n"
            "Source: https://www.gov.br/pf/pt-br/assuntos/noticias/2026/09/exemplo\n"
            "A Polícia Federal prendeu um homem por abuso sexual infantojuvenil na operação.\n"
            "Preso\n"
        )
        translated = []

        def _fake_translate(chunk: str) -> str:
            translated.append(chunk)
            return chunk.upper()

        out = it.normalize_international_text(sample, "BRAZIL PF", translate=_fake_translate)
        self.assertIn("RESUMO\n", out)
        self.assertIn("PRESO\n", out)
        self.assertIn("Source: https://www.gov.br/pf/pt-br/assuntos/noticias/2026/09/exemplo\n", out)
        self.assertIn("Publication date: 2026-09-01\n", out)

    def test_wrapped_source_url_fragments_are_preserved(self):
        sample = (
            "Publication date: 2026-09-01\n"
            "Source: https://www.gov.br/pf/pt-br/assuntos/noticias/2026/09/\n"
            "operacao-exemplo-parte-1/\n"
            "parte-2\n"
            "A Polícia Federal prendeu um homem por abuso sexual infantojuvenil na operação.\n"
        )
        out = it.normalize_international_text(sample, "BRAZIL PF", translate=lambda s: s.upper())
        self.assertIn(
            "Source: https://www.gov.br/pf/pt-br/assuntos/noticias/2026/09/\n"
            "operacao-exemplo-parte-1/\n"
            "parte-2\n",
            out,
        )
        self.assertIn("POLÍCIA FEDERAL", out)

    def test_blank_line_terminates_source_url_continuation(self):
        sample = (
            "Source: https://www.gov.br/pf/pt-br/assuntos/noticias/2026/09/\n"
            "operacao-exemplo\n"
            "\n"
            "Conclusao\n"
            "A Polícia Federal prendeu um homem por abuso sexual infantojuvenil na operação.\n"
        )
        out = it.normalize_international_text(sample, "BRAZIL PF", translate=lambda s: s.upper())
        self.assertIn("operacao-exemplo\n", out)
        self.assertIn("CONCLUSAO\n", out)

    def test_publication_date_does_not_start_url_continuation(self):
        sample = (
            "Publication date: 2026-09-01\n"
            "Operacao\n"
            "A Polícia Federal prendeu um homem por abuso sexual infantojuvenil na operação.\n"
        )
        out = it.normalize_international_text(sample, "BRAZIL PF", translate=lambda s: s.upper())
        self.assertIn("Publication date: 2026-09-01\n", out)
        self.assertIn("OPERACAO\n", out)

    def test_english_text_still_skips_translation(self):
        sample = (
            "Summary\n"
            "Source: https://www.afp.gov.au/news-centre/media-release/example\n"
            "He was sentenced for child exploitation offences.\n"
        )
        calls = []

        def _boom(_chunk: str) -> str:
            calls.append(1)
            raise AssertionError("should not translate English text")

        out = it.normalize_international_text(sample, "AFP", translate=_boom)
        self.assertEqual(out, sample)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
