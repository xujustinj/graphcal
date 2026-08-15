from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field

from .channel import Channel
from .graph import Entity, Fact
from .mention import Mention
from .provenance import Provenance
from .trust import Trust


class AddEntityOp(BaseModel):
    op: Literal["add_entity"] = "add_entity"
    entity: Entity


class AddFactOp(BaseModel):
    op: Literal["add_fact"] = "add_fact"
    fact: Fact


class AddMentionOp(BaseModel):
    op: Literal["add_mention"] = "add_mention"
    mention: Mention


class AddChannelOp(BaseModel):
    op: Literal["add_channel"] = "add_channel"
    channel: Channel


class UpdateGapOp(BaseModel):
    op: Literal["update_gap"] = "update_gap"
    gap_id: str
    status: str | None = None
    detail: str | None = None
    snooze_until: str | None = None
    attempts: int | None = None


class SetTrustOp(BaseModel):
    op: Literal["set_trust"] = "set_trust"
    target: Literal["entity", "fact", "mention"]
    target_id: str
    trust: Trust


class UpdateEntityOp(BaseModel):
    op: Literal["update_entity"] = "update_entity"
    entity_id: str
    name: str | None = None
    time_start: str | None = None
    time_end: str | None = None
    notes: str | None = None
    uri: str | None = None
    media_type: str | None = None
    content_hash: str | None = None


DiffOperation = Annotated[
    Union[
        AddEntityOp,
        AddFactOp,
        AddMentionOp,
        AddChannelOp,
        UpdateEntityOp,
        UpdateGapOp,
        SetTrustOp,
    ],
    Field(discriminator="op"),
]


class GraphDiff(BaseModel):
    summary: str
    operations: list[DiffOperation] = Field(default_factory=list)
    provenance: Provenance | None = None
    trust: Trust | None = None
