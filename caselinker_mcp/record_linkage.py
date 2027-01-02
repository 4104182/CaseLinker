"""Per-case record links. Local sqlite, read-only, one case at a time."""

from __future__ import annotations

from typing import Any, Optional

from caselinker.linkage.engine import PRECISION, links_for_case


def record_links(case_id: str, *, limit: int = 20, db_path: Optional[str] = None) -> dict[str, Any]:
    """Candidates for one case. The full-corpus recall is the report script, not this call."""
    normalized_case_id = case_id.strip() if isinstance(case_id, str) else ""
    if not normalized_case_id:
        return {
            "error": "case_id is required",
            "write": False,
            "tool_kind": "READ",
            "precision": PRECISION,
        }
    from pathlib import Path
    resolved_db = Path(db_path.strip()) if isinstance(db_path, str) and db_path.strip() else None
    return links_for_case(normalized_case_id, db_path=resolved_db, limit=limit)
