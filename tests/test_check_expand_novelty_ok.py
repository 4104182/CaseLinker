import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import collector.check_expand_novelty as cen


class CheckExpandNoveltyOkTest(unittest.TestCase):
    def _make_case(self, case_id: str, url: str, body: str) -> cen.CaseRec:
        return cen.CaseRec(
            case_id=case_id,
            source_url=url,
            url_norm=cen.normalize_url(url),
            slug=cen.slug_from_url(url),
            body=body,
            fingerprint=cen.body_fingerprint(body),
            headline=body[:60].lower(),
        )

    def _run_main_with_mocks(
        self,
        *,
        baseline_urls: set[str],
        expansion_urls: set[str],
        dup_pairs: list[tuple[str, list[str]]],
        new_urls: list[str] | None = None,
    ) -> int:
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            baseline_pdf = td / "baseline.pdf"
            merged_pdf = td / "merged.pdf"
            baseline_pdf.write_bytes(b"%PDF-1.4\n")
            merged_pdf.write_bytes(b"%PDF-1.4\n")

            argv = [
                "check_expand_novelty.py",
                "--pdf",
                str(merged_pdf),
                "--baseline",
                str(baseline_pdf),
                "--source",
                "KY SP",
            ]
            if new_urls is not None:
                urls_file = td / "new_urls.txt"
                urls_file.write_text("\n".join(new_urls) + "\n", encoding="utf-8")
                argv.extend(["--new-urls-file", str(urls_file)])

            base_case = self._make_case(
                "c1",
                "https://example.org/news/base-case/",
                "Unique baseline article body about case one with enough words to fingerprint cleanly.",
            )
            new_case = self._make_case(
                "c2",
                "https://example.org/news/new-case/",
                "Completely different expansion article body about case two with distinct wording.",
            )

            def fake_cases(path: Path, source: str):
                return [base_case] if path == baseline_pdf.resolve() else [base_case, new_case]

            with (
                mock.patch.object(sys, "argv", argv),
                mock.patch.object(cen, "cases_from_pdf", side_effect=fake_cases),
                mock.patch.object(
                    cen,
                    "url_set_report",
                    return_value=(baseline_urls, expansion_urls, baseline_urls | expansion_urls, dup_pairs),
                ),
                mock.patch.object(cen, "all_source_urls_from_pdf", return_value=[]),
            ):
                return cen.main()

    def test_main_returns_zero_when_all_checks_clean(self) -> None:
        base_norm = cen.normalize_url("https://example.org/news/base-case/")
        new_norm = cen.normalize_url("https://example.org/news/new-case/")
        rc = self._run_main_with_mocks(
            baseline_urls={base_norm},
            expansion_urls={new_norm},
            dup_pairs=[],
            new_urls=["https://example.org/news/new-case/"],
        )
        self.assertEqual(rc, 0)

    def test_main_fails_on_url_double_dip(self) -> None:
        base_norm = cen.normalize_url("https://example.org/news/base-case/")
        new_norm = cen.normalize_url("https://example.org/news/new-case/")
        rc = self._run_main_with_mocks(
            baseline_urls={base_norm},
            expansion_urls={new_norm},
            dup_pairs=[],
            new_urls=[
                "https://example.org/news/new-case/",
                "https://example.org/news/base-case/",
            ],
        )
        self.assertEqual(rc, 1)

    def test_main_fails_on_harvest_missing_url(self) -> None:
        base_norm = cen.normalize_url("https://example.org/news/base-case/")
        new_norm = cen.normalize_url("https://example.org/news/new-case/")
        rc = self._run_main_with_mocks(
            baseline_urls={base_norm},
            expansion_urls={new_norm},
            dup_pairs=[],
            new_urls=[
                "https://example.org/news/new-case/",
                "https://example.org/news/missing-from-pdf/",
            ],
        )
        self.assertEqual(rc, 1)

    def test_main_fails_on_duplicate_source_url_in_merged_pdf(self) -> None:
        base_norm = cen.normalize_url("https://example.org/news/base-case/")
        new_norm = cen.normalize_url("https://example.org/news/new-case/")
        rc = self._run_main_with_mocks(
            baseline_urls={base_norm},
            expansion_urls={new_norm},
            dup_pairs=[(new_norm, ["1", "2"])],
            new_urls=["https://example.org/news/new-case/"],
        )
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
