from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .models.diff import GraphDiff
from .models.graph import Entity, KnowledgeGraph
from .services.diff_apply import DiffApplyError, apply_diff
from .services.extraction import extract_diff
from .services.store import GraphStore

router = APIRouter(prefix="/api")
store = GraphStore()


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    message_id: str
    diff: GraphDiff


class ApplyDiffRequest(BaseModel):
    diff: GraphDiff


class ApplyDiffResponse(BaseModel):
    graph: KnowledgeGraph


@router.get("/graph", response_model=KnowledgeGraph)
def get_graph() -> KnowledgeGraph:
    return store.load()


@router.get("/entities/{entity_id}", response_model=Entity)
def get_entity(entity_id: str) -> Entity:
    graph = store.load()
    entity = graph.entity_by_id(entity_id)
    if entity is None:
        raise HTTPException(status_code=404, detail="Entity not found")
    return entity


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    graph = store.load()
    message_record = store.append_message(graph, "user", message)
    diff = extract_diff(graph, message)
    store.append_message(
        graph,
        "assistant",
        diff.summary if diff.operations else "I couldn't extract anything structured from that.",
    )
    store.save(graph)
    return ChatResponse(message_id=message_record.id, diff=diff)


@router.post("/graph/apply", response_model=ApplyDiffResponse)
def apply_graph_diff(request: ApplyDiffRequest) -> ApplyDiffResponse:
    graph = store.load()
    try:
        updated = apply_diff(graph, request.diff)
    except DiffApplyError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    store.save(updated)
    return ApplyDiffResponse(graph=updated)
