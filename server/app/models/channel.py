from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from .provenance import ClientKind

ReviewMode = Literal["propose", "auto_apply"]

WEB_CHAT_CHANNEL_ID = "channel_web_chat"


class Channel(BaseModel):
    id: str
    name: str
    kind: str
    client_kind: ClientKind
    review_mode: ReviewMode = "propose"
    config: dict[str, Any] = Field(default_factory=dict)


def web_chat_channel() -> Channel:
    return Channel(
        id=WEB_CHAT_CHANNEL_ID,
        name="Web chat",
        kind="web_chat",
        client_kind="natural_language",
        review_mode="propose",
    )
