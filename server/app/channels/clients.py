from __future__ import annotations

from typing import Protocol

from ..models.channel import WEB_CHAT_CHANNEL_ID
from ..models.diff import GraphDiff
from ..models.graph import KnowledgeGraph
from ..models.provenance import Provenance
from ..services.diff_apply import apply_diff
from ..services.extraction import extract_diff
from ..services.store import GraphStore


class NaturalLanguageClient(Protocol):
    def submit_statement(self, text: str, *, channel_id: str = WEB_CHAT_CHANNEL_ID) -> GraphDiff:
        ...


class StructuredClient(Protocol):
    def submit_diff(self, diff: GraphDiff, *, channel_id: str | None = None) -> KnowledgeGraph:
        ...


class GraphCalClients:
    """The two doors into GraphCal. Channels never write the graph except through these."""

    def __init__(self, store: GraphStore) -> None:
        self.store = store

    def submit_statement(
        self, text: str, *, channel_id: str = WEB_CHAT_CHANNEL_ID
    ) -> tuple[str, GraphDiff]:
        graph = self.store.load()
        if graph.channel_by_id(channel_id) is None:
            raise ValueError(f"Unknown channel: {channel_id}")
        message = self.store.append_message(graph, "user", text, channel_id=channel_id)
        diff = extract_diff(graph, text, channel_id=channel_id)
        self.store.append_message(
            graph,
            "assistant",
            diff.summary if diff.operations else "I couldn't extract anything structured from that.",
            channel_id=channel_id,
        )
        self.store.save(graph)
        return message.id, diff

    def submit_diff(self, diff: GraphDiff, *, channel_id: str | None = None) -> KnowledgeGraph:
        graph = self.store.load()
        stamped = _stamp_structured_provenance(graph, diff, channel_id)
        updated = apply_diff(graph, stamped)
        self.store.save(updated)
        return updated


def _stamp_structured_provenance(
    graph: KnowledgeGraph, diff: GraphDiff, channel_id: str | None
) -> GraphDiff:
    if diff.provenance is not None:
        return diff
    resolved_channel_id = channel_id or WEB_CHAT_CHANNEL_ID
    if graph.channel_by_id(resolved_channel_id) is None and resolved_channel_id != WEB_CHAT_CHANNEL_ID:
        # New channels may arrive in the same diff via add_channel.
        pass
    return diff.model_copy(
        update={
            "provenance": Provenance(
                channel_id=resolved_channel_id,
                client_kind="structured",
            )
        }
    )
