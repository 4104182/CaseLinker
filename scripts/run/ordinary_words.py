#!/usr/bin/env python3
"""Rebuild the list of ordinary words that court snippets may show (src/processing/court/ordinary_words.txt).

A word is on it when at least 5 press releases from at least 3 sources write it in small letters, so a handle
or a name typed in small letters never is. Reads the releases of a local database; writes only the list.

    python scripts/run/ordinary_words.py --db caselinker.db
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import tempfile
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from typing import Iterable, List, Tuple


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"Non-finite JSON constant not allowed: {value}")


OUT = Path(__file__).resolve().parents[2] / "src" / "processing" / "court" / "ordinary_words.txt"
RELEASES, SOURCES = 5, 3
_SMALL = re.compile(r"(?<![\w@#./'’-])[a-z]+(?:['’][a-z]+)?(?![\w@/])")


def words(releases: Iterable[Tuple[str, str]]) -> List[str]:
    """``releases`` yields (source, text)."""
    seen, sources = Counter(), defaultdict(set)
    for source, text in releases:
        for word in set(_SMALL.findall(text)):
            seen[word] += 1
            sources[word].add(source)
    return sorted(word for word, n in seen.items() if n >= RELEASES and len(sources[word]) >= SOURCES)


def _case_text(raw: str | None) -> str:
    try:
        data = json.loads(raw or "{}", parse_constant=_reject_json_constant)
    except (TypeError, ValueError):
        return ""
    return data.get("case_text") or "" if isinstance(data, dict) else ""


def _write_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", type=Path, default=Path("caselinker.db"))
    args = parser.parse_args()
    with closing(sqlite3.connect(f"{args.db.resolve().as_uri()}?mode=ro", uri=True)) as db:
        found = words((source, _case_text(raw)) for source, raw in db.execute("SELECT source, raw_data FROM cases"))
    _write_atomic(OUT, "\n".join(found) + "\n")
    print(f"{len(found)} words -> {OUT}")


if __name__ == "__main__":
    main()
