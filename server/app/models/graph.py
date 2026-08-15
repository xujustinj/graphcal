from __future__ import annotations

from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field

from .channel import Channel, WEB_CHAT_CHANNEL_ID, web_chat_channel
from .gap import Gap
from .mention import Mention
from .provenance import Provenance
from .trust import Trust

EntityType = Literal[
    "self",
    "person",
    "place",
    "event",
    "organization",
    "thing",
    "artifact",
    "channel",
]


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


class Entity(BaseModel):
    id: str
    entity_type: EntityType
    name: str
    time_start: str | None = None
    time_end: str | None = None
    notes: str | None = None
    uri: str | None = None
    media_type: str | None = None
    content_hash: str | None = None
    trust: Trust | None = None


class Fact(BaseModel):
    id: str
    subject_id: str
    predicate: str
    object_id: str
    time: str | None = None
    time_start: str | None = None
    time_end: str | None = None
    source_message: str | None = None
    attributes: dict[str, Any] | None = None
    provenance: Provenance | None = None
    trust: Trust | None = None


class ChatMessage(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    created_at: str
    channel_id: str = WEB_CHAT_CHANNEL_ID


class KnowledgeGraph(BaseModel):
    entities: list[Entity] = Field(default_factory=list)
    facts: list[Fact] = Field(default_factory=list)
    mentions: list[Mention] = Field(default_factory=list)
    gaps: list[Gap] = Field(default_factory=list)
    channels: list[Channel] = Field(default_factory=list)
    messages: list[ChatMessage] = Field(default_factory=list)

    @classmethod
    def empty(cls) -> KnowledgeGraph:
        channel = web_chat_channel()
        return cls(
            entities=[
                Entity(id="self", entity_type="self", name="Me"),
                Entity(id=channel.id, entity_type="channel", name=channel.name),
            ],
            channels=[channel],
        )

    def ensure_defaults(self) -> KnowledgeGraph:
        if self.entity_by_id("self") is None:
            self.entities.insert(0, Entity(id="self", entity_type="self", name="Me"))
        channel = web_chat_channel()
        if self.channel_by_id(channel.id) is None:
            self.channels.append(channel)
        if self.entity_by_id(channel.id) is None:
            self.entities.append(Entity(id=channel.id, entity_type="channel", name=channel.name))
        return self

    def entity_by_id(self, entity_id: str) -> Entity | None:
        return next((e for e in self.entities if e.id == entity_id), None)

    def entity_by_name(self, name: str) -> Entity | None:
        lowered = name.strip().lower()
        return next(
            (e for e in self.entities if e.name.strip().lower() == lowered),
            None,
        )

    def channel_by_id(self, channel_id: str) -> Channel | None:
        return next((c for c in self.channels if c.id == channel_id), None)

    def mention_by_id(self, mention_id: str) -> Mention | None:
        return next((m for m in self.mentions if m.id == mention_id), None)

    def fact_by_id(self, fact_id: str) -> Fact | None:
        return next((f for f in self.facts if f.id == fact_id), None)

    def gap_by_id(self, gap_id: str) -> Gap | None:
        return next((g for g in self.gaps if g.id == gap_id), None)

    def gaps_for_entity(self, entity_id: str) -> list[Gap]:
        return [g for g in self.gaps if g.subject_id == entity_id]

    def open_gaps(self) -> list[Gap]:
        return [g for g in self.gaps if g.status in {"open", "proposed"}]

    def facts_for_entity(self, entity_id: str) -> list[Fact]:
        return [
            f
            for f in self.facts
            if f.subject_id == entity_id or f.object_id == entity_id
        ]

    def mentions_of_entity(self, entity_id: str) -> list[Mention]:
        return [m for m in self.mentions if m.entity_id == entity_id]

    def mentions_in_artifact(self, artifact_id: str) -> list[Mention]:
        return [m for m in self.mentions if m.artifact_id == artifact_id]
