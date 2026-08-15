from __future__ import annotations

from datetime import datetime, timezone

from ..config import DATA_DIR, GRAPH_PATH
from ..models.channel import WEB_CHAT_CHANNEL_ID
from ..models.graph import ChatMessage, KnowledgeGraph, new_id


class GraphStore:
    def __init__(self, path=GRAPH_PATH) -> None:
        self.path = path

    def load(self) -> KnowledgeGraph:
        if not self.path.exists():
            return KnowledgeGraph.empty()
        with self.path.open() as handle:
            graph = KnowledgeGraph.model_validate_json(handle.read())
        return graph.ensure_defaults()

    def save(self, graph: KnowledgeGraph) -> None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with self.path.open("w") as handle:
            handle.write(graph.model_dump_json(indent=2))

    def append_message(
        self,
        graph: KnowledgeGraph,
        role: str,
        content: str,
        *,
        channel_id: str = WEB_CHAT_CHANNEL_ID,
    ) -> ChatMessage:
        message = ChatMessage(
            id=new_id("msg"),
            role=role,  # type: ignore[arg-type]
            content=content,
            created_at=datetime.now(timezone.utc).isoformat(),
            channel_id=channel_id,
        )
        graph.messages.append(message)
        return message
