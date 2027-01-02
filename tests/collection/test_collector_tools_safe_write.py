"""Tests that collector_tools writes RECAP PDFs atomically and refuses symlinks."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from caselinker_mcp.collector_tools import save_free_key_targets


class TestCollectorToolsSafeWrite(unittest.TestCase):
    def test_save_free_key_targets_refuses_symlink_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            dest_dir = base / "out"
            dest_dir.mkdir()
            outside = base / "outside.txt"
            outside.write_text("KEEP_ME", encoding="utf-8")

            target = dest_dir / "indictment.pdf"
            target.symlink_to(outside)

            result = save_free_key_targets(
                [("1", "Indictment", "indictment")],
                lookup=lambda _entry: {
                    "id": 99,
                    "is_available": True,
                    "filepath_local": "recap/indictment.pdf",
                },
                download=lambda _fp: b"%PDF-1.4\nmalicious\n",
                dest_dir=dest_dir,
            )

            self.assertEqual(outside.read_text(encoding="utf-8"), "KEEP_ME")
            self.assertEqual(result["saved"], [])
            self.assertEqual(len(result["errors"]), 1)
            self.assertIn("symlink", result["errors"][0]["error"].lower())

    def test_save_free_key_targets_writes_valid_pdf_atomically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest_dir = Path(tmp) / "out"
            payload = b"%PDF-1.4\nhello\n"
            result = save_free_key_targets(
                [("1", "Indictment", "indictment")],
                lookup=lambda _entry: {
                    "id": 42,
                    "is_available": True,
                    "filepath_local": "recap/indictment.pdf",
                },
                download=lambda _fp: payload,
                dest_dir=dest_dir,
            )

            self.assertEqual(result["errors"], [])
            self.assertEqual(len(result["saved"]), 1)
            written = dest_dir / "indictment.pdf"
            self.assertEqual(written.read_bytes(), payload)
            self.assertFalse(any(p.name.startswith(".tmp-") for p in dest_dir.iterdir()))


if __name__ == "__main__":
    unittest.main()
