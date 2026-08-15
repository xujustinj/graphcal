from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .channels.clients import GraphCalClients
from .models.channel import WEB_CHAT_CHANNEL_ID, Channel
from .models.diff import AddChannelOp, GraphDiff
from .models.graph import Entity, Fact, KnowledgeGraph
from .models.mention import Mention
from .services.diff_apply import DiffApplyError
from .services.store import GraphStore

router = APIRouter(prefix="/api")
store = GraphStore()
clients = GraphCalClients(store)


class ChatRequest(BaseModel):
    message: str
    channel_id: str = WEB_CHAT_CHANNEL_ID


class ChatResponse(BaseModel):
    message_id: str
    diff: GraphDiff


class ApplyDiffRequest(BaseModel):
    diff: GraphDiff
    channel_id: str | None = None


class ApplyDiffResponse(BaseModel):
    graph: KnowledgeGraph


class EntityFocusResponse(BaseModel):
    entity: Entity
    facts: list[Fact]
    mentions: list[Mention]
    mentions_in_artifact: list[Mention]


@router.get("/graph", response_model=KnowledgeGraph)
def get_graph() -> KnowledgeGraph:
    return store.load()


@router.get("/channels", response_model=list[Channel])
def list_channels() -> list[Channel]:
    return store.load().channels


@router.post("/channels", response_model=Channel)
def create_channel(channel: Channel) -> Channel:
    graph = store.load()
    if graph.channel_by_id(channel.id) is not None:
        raise HTTPException(status_code=409, detail=f"Channel already exists: {channel.id}")
    try:
        clients.submit_diff(
            GraphDiff(
                summary=f"Register channel {channel.name}",
                operations=[AddChannelOp(channel=channel)],
            )
        )
    except DiffApplyError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return channel


@router.get("/entities/{entity_id}", response_model=EntityFocusResponse)
def get_entity(entity_id: str) -> EntityFocusResponse:
    graph = store.load()
    entity = graph.entity_by_id(entity_id)
    if entity is None:
        raise HTTPException(status_code=404, detail="Entity not found")
    return EntityFocusResponse(
        entity=entity,
        facts=graph.facts_for_entity(entity_id),
        mentions=graph.mentions_of_entity(entity_id),
        mentions_in_artifact=graph.mentions_in_artifact(entity_id),
    )


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    try:
        message_id, diff = clients.submit_statement(message, channel_id=request.channel_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return ChatResponse(message_id=message_id, diff=diff)


@router.post("/graph/apply", response_model=ApplyDiffResponse)
def apply_graph_diff(request: ApplyDiffRequest) -> ApplyDiffResponse:
    try:
        updated = clients.submit_diff(request.diff, channel_id=request.channel_id)
    except DiffApplyError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return ApplyDiffResponse(graph=updated)
