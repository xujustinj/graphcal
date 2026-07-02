from __future__ import annotations

import json
from datetime import datetime, timezone

from ..config import DATA_DIR, GRAPH_PATH
from ..models.graph import ChatMessage, KnowledgeGraph, new_id


class GraphStore:
    def __init__(self, path=GRAPH_PATH) -> None:
        self.path = path

    def load(self) -> KnowledgeGraph:
        if not self.path.exists():
            return KnowledgeGraph.empty()
        with self.path.open() as handle:
            return KnowledgeGraph.model_validate_json(handle.read())

    def save(self, graph: KnowledgeGraph) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with self.path.open("w") as handle:
            handle.write(graph.model_dump_json(indent=2))

    def append_message(self, graph: KnowledgeGraph, role: str, content: str) -> ChatMessage:
        message = ChatMessage(
            id=new_id("msg"),
            role=role,  # type: ignore[arg-type]
            content=content,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        graph.messages.append(message)
        return message
