from __future__ import annotations

from typing import Literal

Trust = Literal["explicit", "approved", "automatic"]

HUMAN_TRUST: frozenset[str] = frozenset({"explicit", "approved"})


def is_human_backed(trust: Trust | None) -> bool:
    return trust in HUMAN_TRUST


def resolve_trust(record_trust: Trust | None, diff_trust: Trust | None) -> Trust:
    """Stamp trust onto a record.

    Unset records inherit the diff. A human-backed diff (the user applied or
    asserted it) elevates automatic machine labels. Explicit/approved on a
    record is never lowered.
    """

    inherited = diff_trust or "automatic"
    if record_trust is None:
        return inherited
    if is_human_backed(record_trust):
        return record_trust
    if is_human_backed(inherited):
        return inherited
    return record_trust
