from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

ClientKind = Literal["natural_language", "structured"]


class Provenance(BaseModel):
    channel_id: str
    client_kind: ClientKind
    source_ref: str | None = None
    ingested_at: str | None = None
