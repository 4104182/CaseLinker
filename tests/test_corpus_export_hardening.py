"""Hardening tests for run/corpus_export.py."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import threading
import unittest
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import run.corpus_export as corpus_export


class TestCorpusExportHardening(unittest.TestCase):
    def test_jsonable_sanitizes_nonfinite_float_and_decimal(self) -> None:
        self.assertIsNone(corpus_export._jsonable(float("nan")))
        self.assertIsNone(corpus_export._jsonable(float("inf")))
        self.assertIsNone(corpus_export._jsonable(float("-inf")))
        self.assertIsNone(corpus_export._jsonable(Decimal("NaN")))
        self.assertIsNone(corpus_export._jsonable(Decimal("Infinity")))
        self.assertIsNone(corpus_export._jsonable(Decimal("-Infinity")))
        self.assertEqual(corpus_export._jsonable(Decimal("42.0")), 42)
        self.assertEqual(corpus_export._jsonable(Decimal("3.5")), 3.5)
        self.assertEqual(corpus_export._jsonable(Decimal("1e400")), 10**400)
        self.assertEqual(corpus_export._jsonable(True), True)
        self.assertEqual(corpus_export._jsonable(1.25), 1.25)

    def test_iter_corpus_json_handles_nonfinite_sqlite_float(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "corpus.db"
            conn = sqlite3.connect(db)
            conn.execute("CREATE TABLE cases (id TEXT, victim_count REAL)")
            conn.execute("INSERT INTO cases (id, victim_count) VALUES (?, ?)", ("c1", float("inf")))
            conn.execute("INSERT INTO cases (id, victim_count) VALUES (?, ?)", ("c2", float("-inf")))
            conn.execute("INSERT INTO cases (id, victim_count) VALUES (?, ?)", ("c3", 2.0))
            conn.commit()
            conn.close()

            payload = json.loads(b"".join(corpus_export.iter_corpus_json(SimpleNamespace(db_path=str(db)))))
            self.assertEqual(
                payload["cases"],
                [
                    {"id": "c1", "victim_count": None},
                    {"id": "c2", "victim_count": None},
                    {"id": "c3", "victim_count": 2.0},
                ],
            )

    def test_open_sqlite_is_read_only_and_does_not_create_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            missing = Path(td) / "does_not_exist.db"
            with self.assertRaises(sqlite3.OperationalError):
                corpus_export._open(SimpleNamespace(db_path=str(missing)))
            self.assertFalse(missing.exists())

    def test_early_close_does_not_block_producer_on_full_queue(self) -> None:
        real_queue = corpus_export.queue.Queue
        thread_errors: list[Exception] = []

        class TightQueue(real_queue):
            def put(self, item, block=True, timeout=None):
                if item is None and block and timeout is None:
                    err = RuntimeError("blocking sentinel put when stop may be set")
                    thread_errors.append(err)
                    raise err
                return super().put(item, block=block, timeout=timeout)

        def fake_generate(_storage):
            for i in range(20):
                yield f'"{i}",'.encode()

        with (
            mock.patch.object(corpus_export, "_generate", side_effect=fake_generate),
            mock.patch.object(corpus_export.queue, "Queue", TightQueue),
        ):
            gen = corpus_export.iter_corpus_json(SimpleNamespace(db_path="unused"))
            first = next(gen)
            self.assertEqual(first, b'"0",')
            gen.close()

        self.assertEqual(thread_errors, [])
        alive = [t for t in threading.enumerate() if t.name == "corpus-export"]
        self.assertEqual(alive, [])


if __name__ == "__main__":
    unittest.main()
