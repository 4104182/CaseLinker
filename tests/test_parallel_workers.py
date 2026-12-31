"""Regression tests for non-positive INGEST_WORKERS handling."""

from __future__ import annotations

import pytest

from src import parallel


@pytest.mark.parametrize("raw", ["", "0", "-1", "-4"])
def test_ingest_workers_falls_back_on_nonpositive(monkeypatch, raw: str) -> None:
    monkeypatch.setenv("INGEST_WORKERS", raw)
    monkeypatch.setattr(parallel, "default_workers", lambda: 3)

    assert parallel.ingest_workers() == 3


def test_ingest_workers_uses_positive_value(monkeypatch) -> None:
    monkeypatch.setenv("INGEST_WORKERS", "5")
    monkeypatch.setattr(parallel, "default_workers", lambda: 3)

    assert parallel.ingest_workers() == 5
