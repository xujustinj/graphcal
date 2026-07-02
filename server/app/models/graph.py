from __future__ import annotations

from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field

EntityType = Literal["self", "person", "place", "event", "organization", "thing"]


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


class Entity(BaseModel):
    id: str
    entity_type: EntityType
    name: str
    time_start: str | None = None
    time_end: str | None = None
    notes: str | None = None


class Fact(BaseModel):
    id: str
    subject_id: str
    predicate: str
    object_id: str
    time: str | None = None
    time_start: str | None = None
    time_end: str | None = None
    source_message: str | None = None


class ChatMessage(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    created_at: str


class KnowledgeGraph(BaseModel):
    entities: list[Entity] = Field(default_factory=list)
    facts: list[Fact] = Field(default_factory=list)
    messages: list[ChatMessage] = Field(default_factory=list)

    @classmethod
    def empty(cls) -> KnowledgeGraph:
        self_entity = Entity(
            id="self",
            entity_type="self",
            name="Me",
        )
        return cls(entities=[self_entity])

    def entity_by_id(self, entity_id: str) -> Entity | None:
        return next((e for e in self.entities if e.id == entity_id), None)

    def entity_by_name(self, name: str) -> Entity | None:
        lowered = name.strip().lower()
        return next(
            (e for e in self.entities if e.name.strip().lower() == lowered),
            None,
        )

    def facts_for_entity(self, entity_id: str) -> list[Fact]:
        return [
            f
            for f in self.facts
            if f.subject_id == entity_id or f.object_id == entity_id
        ]
