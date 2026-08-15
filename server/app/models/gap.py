from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from .provenance import Provenance

GapKind = Literal[
    "missing_spatial_mention",
    "unverified_fact",
    "duplicate_entity",
    "dangling_uri",
    "open_interval",
]
GapStatus = Literal["open", "proposed", "snoozed", "resolved", "dismissed"]


def gap_id(kind: GapKind, subject_id: str) -> str:
    return f"gap_{kind}_{subject_id}"


class Gap(BaseModel):
    """An explicit hole in the graph. Rot is implicit incompleteness; a gap is a work item."""

    id: str
    kind: GapKind
    subject_id: str
    status: GapStatus = "open"
    detail: str | None = None
    attempts: int = 0
    snooze_until: str | None = None
    resolved_by: str | None = None
    provenance: Provenance | None = None
