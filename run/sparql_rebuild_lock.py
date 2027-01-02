"""Rebuild fence for the public SPARQL proxy.

A full bulk reload of the store takes about five minutes.
Oxigraph does not expose a documented atomic swap that lets queries keep
seeing a consistent previous dataset for the whole upload, so /sparql returns
503 while a rebuild holds this lock.

The lock is a file (same container as the web process — the production rebuild
path is railway ssh on the web service) plus an optional Redis key so extra
web replicas 503 too when REDIS_URL is set.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
REDIS_KEY = "caselinker:sparql_rebuild"
# Long enough for a full-corpus bulk load; crashed rebuilds expire instead of 503ing forever.
REDIS_TTL_S = 30 * 60


def lock_path() -> Path:
    return Path(os.environ.get("SPARQL_REBUILD_LOCK", "/tmp/caselinker-sparql-rebuild.lock"))


def acquire_rebuild_lock() -> Path:
    path = lock_path()
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(datetime.now(timezone.utc).isoformat())
    _redis_set_flag()
    return path


def release_rebuild_lock() -> None:
    path = lock_path()
    if not path.is_symlink():
        path.unlink(missing_ok=True)
    _redis_clear_flag()


def rebuild_in_progress() -> bool:
    path = lock_path()
    if not path.is_symlink() and path.is_file():
        return True
    return _redis_flag_set()


def _redis_set_flag() -> None:
    try:
        from redis_cache import set_cached

        set_cached(REDIS_KEY, {"active": True}, ttl=REDIS_TTL_S)
    except Exception:
        return


def _redis_clear_flag() -> None:
    try:
        from redis_cache import invalidate_cache_pattern

        invalidate_cache_pattern(REDIS_KEY)
    except Exception:
        return


def _redis_flag_set() -> bool:
    try:
        from redis_cache import get_cached

        return get_cached(REDIS_KEY) is not None
    except Exception:
        return False
