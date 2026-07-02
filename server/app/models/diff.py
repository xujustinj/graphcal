from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field

from .graph import Entity, Fact


class AddEntityOp(BaseModel):
    op: Literal["add_entity"] = "add_entity"
    entity: Entity


class AddFactOp(BaseModel):
    op: Literal["add_fact"] = "add_fact"
    fact: Fact


class UpdateEntityOp(BaseModel):
    op: Literal["update_entity"] = "update_entity"
    entity_id: str
    name: str | None = None
    time_start: str | None = None
    time_end: str | None = None
    notes: str | None = None


DiffOperation = Annotated[
    Union[AddEntityOp, AddFactOp, UpdateEntityOp],
    Field(discriminator="op"),
]


class GraphDiff(BaseModel):
    summary: str
    operations: list[DiffOperation] = Field(default_factory=list)
