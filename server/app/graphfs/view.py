from __future__ import annotations

from ..models.graph import Entity, KnowledgeGraph
from . import parse_graphfs_uri


def view_paths(graph: KnowledgeGraph, artifact: Entity) -> list[str]:
    """Logical paths for one artifact. Same blob, many arrangements; none privileged."""

    if artifact.entity_type != "artifact":
        return []

    content_hash = artifact.content_hash or (
        parse_graphfs_uri(artifact.uri) if artifact.uri else None
    )
    slug = _slug(artifact)
    paths = [f"/blobs/{content_hash or artifact.id}"]
    # Writable /inbox is a mount-only drop zone, not a stored view path.

    channel_ids = _channel_ids_for_artifact(graph, artifact.id)
    for channel_id in sorted(channel_ids):
        paths.append(f"/channels/{channel_id}/{slug}")

    for mention in graph.mentions_in_artifact(artifact.id):
        paths.append(f"/entities/{mention.entity_id}/{slug}")

    date = (artifact.time_start or artifact.time_end or "")[:10]
    if len(date) == 10 and date[4] == "-" and date[7] == "-":
        year, month, day = date.split("-")
        paths.append(f"/time/{year}/{month}/{day}/{slug}")

    # Preserve order but drop duplicates (same entity mentioned twice in one file).
    seen: set[str] = set()
    unique: list[str] = []
    for path in paths:
        if path not in seen:
            seen.add(path)
            unique.append(path)
    return unique


def _channel_ids_for_artifact(graph: KnowledgeGraph, artifact_id: str) -> set[str]:
    channel_ids: set[str] = set()
    for mention in graph.mentions_in_artifact(artifact_id):
        if mention.provenance:
            channel_ids.add(mention.provenance.channel_id)
    for fact in graph.facts_for_entity(artifact_id):
        if fact.provenance:
            channel_ids.add(fact.provenance.channel_id)
    return channel_ids


def _slug(artifact: Entity) -> str:
    if artifact.id:
        return artifact.id
    return artifact.content_hash or "artifact"
