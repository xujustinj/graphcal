from __future__ import annotations

from pydantic import BaseModel

from .locator import Locator
from .provenance import Provenance
from .trust import Trust


class Mention(BaseModel):
    """One occurrence of an entity inside an artifact.

    The same entity may have many mentions, including several inside one artifact.
    """

    id: str
    entity_id: str
    artifact_id: str
    locator: Locator
    time: str | None = None
    confidence: float | None = None
    provenance: Provenance | None = None
    trust: Trust | None = None
