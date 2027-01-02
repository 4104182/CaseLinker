"""Guard against unencoded file:{path}?mode=ro SQLite URI strings."""

from __future__ import annotations

import ast
import sqlite3
import tempfile
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_TARGETS = (
    "collector/pacer/releases2recap.py",
    "src/gate.py",
    "src/linkage/engine.py",
    "src/processing/location_grounding.py",
)


def _uses_raw_file_uri(source: str) -> list[int]:
    tree = ast.parse(source)
    bad: list[int] = []
    for node in ast.walk(tree):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "connect"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "sqlite3"
        ):
            continue
        if not node.args:
            continue
        first = node.args[0]
        if isinstance(first, ast.JoinedStr) and first.values:
            head = first.values[0]
            if isinstance(head, ast.Constant) and isinstance(head.value, str) and head.value.startswith("file:"):
                bad.append(node.lineno)
    return bad


class TestSqliteRoUriGuards(unittest.TestCase):
    def test_targets_use_as_uri_not_raw_file_prefix(self) -> None:
        violations: list[str] = []
        for rel in _TARGETS:
            lines = _uses_raw_file_uri((_REPO_ROOT / rel).read_text(encoding="utf-8"))
            if lines:
                violations.append(f"{rel}:{lines}")
        self.assertEqual(violations, [], f"Unencoded SQLite file: URIs found: {violations}")

    def test_location_grounding_closes_connection(self) -> None:
        src = (_REPO_ROOT / "src/processing/location_grounding.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "load_corpus_locations")
        has_finally_close = any(
            isinstance(n, ast.Try)
            and any(
                isinstance(s, ast.Expr)
                and isinstance(s.value, ast.Call)
                and isinstance(s.value.func, ast.Attribute)
                and s.value.func.attr == "close"
                for s in n.finalbody
            )
            for n in ast.walk(fn)
        )
        self.assertTrue(has_finally_close, "load_corpus_locations must close conn in finally")

    def test_as_uri_opens_special_char_paths_read_only(self) -> None:
        for name in ("cases#frag.db", "cases?mode=rw.db", "cases%20name.db"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                db = Path(tmp) / name
                writer = sqlite3.connect(db)
                writer.execute("CREATE TABLE t (x INT)")
                writer.execute("INSERT INTO t VALUES (1)")
                writer.commit()
                writer.close()

                conn = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True)
                try:
                    self.assertEqual(conn.execute("SELECT x FROM t").fetchall(), [(1,)])
                    with self.assertRaises(sqlite3.OperationalError):
                        conn.execute("CREATE TABLE bad (x INT)")
                finally:
                    conn.close()


if __name__ == "__main__":
    unittest.main()
