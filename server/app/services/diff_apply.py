from __future__ import annotations

from ..models.diff import (
    AddChannelOp,
    AddEntityOp,
    AddFactOp,
    AddMentionOp,
    GraphDiff,
    SetTrustOp,
    UpdateEntityOp,
    UpdateGapOp,
)
from ..models.graph import Entity, Fact, KnowledgeGraph
from ..models.mention import Mention
from ..models.provenance import Provenance
from ..models.trust import Trust, resolve_trust
from .healing import reconcile_gaps

TRUST_RANK = {"automatic": 0, "approved": 1, "explicit": 2}


class DiffApplyError(ValueError):
    pass


def apply_diff(graph: KnowledgeGraph, diff: GraphDiff) -> KnowledgeGraph:
    updated = graph.model_copy(deep=True).ensure_defaults()
    pending_entity_ids: set[str] = {entity.id for entity in updated.entities}
    pending_mention_ids: set[str] = {mention.id for mention in updated.mentions}
    pending_channel_ids: set[str] = {channel.id for channel in updated.channels}
    provenance = diff.provenance
    diff_trust = diff.trust

    for operation in diff.operations:
        if isinstance(operation, AddEntityOp):
            entity = _with_trust(operation.entity, diff_trust)
            if entity.id in pending_entity_ids:
                raise DiffApplyError(f"Entity already exists: {entity.id}")
            if entity.entity_type == "self" and any(
                existing.entity_type == "self" for existing in updated.entities
            ):
                raise DiffApplyError("Cannot add a second self entity")
            updated.entities.append(entity)
            pending_entity_ids.add(entity.id)
            continue

        if isinstance(operation, UpdateEntityOp):
            entity = updated.entity_by_id(operation.entity_id)
            if entity is None:
                raise DiffApplyError(f"Unknown entity: {operation.entity_id}")
            index = updated.entities.index(entity)
            updated.entities[index] = entity.model_copy(
                update={
                    key: value
                    for key, value in operation.model_dump(exclude={"op", "entity_id"}).items()
                    if value is not None
                }
            )
            continue

        if isinstance(operation, AddFactOp):
            fact = _with_provenance(operation.fact, provenance)
            fact = _with_trust(fact, diff_trust)
            if fact.subject_id not in pending_entity_ids:
                raise DiffApplyError(f"Unknown subject entity: {fact.subject_id}")
            if fact.object_id not in pending_entity_ids:
                raise DiffApplyError(f"Unknown object entity: {fact.object_id}")
            if any(existing.id == fact.id for existing in updated.facts):
                raise DiffApplyError(f"Fact already exists: {fact.id}")
            updated.facts.append(fact)
            _extend_entity_times(updated, fact)
            continue

        if isinstance(operation, AddMentionOp):
            mention = _with_provenance(operation.mention, provenance)
            mention = _with_trust(mention, diff_trust)
            if mention.entity_id not in pending_entity_ids:
                raise DiffApplyError(f"Unknown mentioned entity: {mention.entity_id}")
            artifact = updated.entity_by_id(mention.artifact_id)
            if mention.artifact_id not in pending_entity_ids:
                raise DiffApplyError(f"Unknown artifact: {mention.artifact_id}")
            if artifact is not None and artifact.entity_type not in {"artifact", "thing"}:
                raise DiffApplyError(
                    f"Mention artifact must be an artifact entity: {mention.artifact_id}"
                )
            if mention.id in pending_mention_ids:
                raise DiffApplyError(f"Mention already exists: {mention.id}")
            updated.mentions.append(mention)
            pending_mention_ids.add(mention.id)
            continue

        if isinstance(operation, AddChannelOp):
            channel = operation.channel
            if channel.id in pending_channel_ids:
                raise DiffApplyError(f"Channel already exists: {channel.id}")
            updated.channels.append(channel)
            pending_channel_ids.add(channel.id)
            if channel.id not in pending_entity_ids:
                updated.entities.append(
                    Entity(id=channel.id, entity_type="channel", name=channel.name)
                )
                pending_entity_ids.add(channel.id)
            continue

        if isinstance(operation, UpdateGapOp):
            gap = updated.gap_by_id(operation.gap_id)
            if gap is None:
                raise DiffApplyError(f"Unknown gap: {operation.gap_id}")
            index = updated.gaps.index(gap)
            updated.gaps[index] = gap.model_copy(
                update={
                    key: value
                    for key, value in operation.model_dump(exclude={"op", "gap_id"}).items()
                    if value is not None
                }
            )
            continue

        if isinstance(operation, SetTrustOp):
            _apply_set_trust(updated, operation)
            continue

    reconcile_gaps(updated, provenance)
    return updated


def _with_trust(record, diff_trust: Trust | None):
    stamped = resolve_trust(record.trust, diff_trust)
    if record.trust == stamped:
        return record
    return record.model_copy(update={"trust": stamped})


def _apply_set_trust(graph: KnowledgeGraph, operation: SetTrustOp) -> None:
    if operation.target == "entity":
        record = graph.entity_by_id(operation.target_id)
        collection = graph.entities
    elif operation.target == "fact":
        record = graph.fact_by_id(operation.target_id)
        collection = graph.facts
    else:
        record = graph.mention_by_id(operation.target_id)
        collection = graph.mentions

    if record is None:
        raise DiffApplyError(f"Unknown {operation.target}: {operation.target_id}")

    current = record.trust or "automatic"
    if TRUST_RANK[operation.trust] < TRUST_RANK[current]:
        raise DiffApplyError(
            f"Cannot downgrade trust from {current} to {operation.trust}"
        )
    index = collection.index(record)
    collection[index] = record.model_copy(update={"trust": operation.trust})


def _with_provenance(record: Fact | Mention, provenance: Provenance | None) -> Fact | Mention:
    if record.provenance is not None or provenance is None:
        return record
    return record.model_copy(update={"provenance": provenance})


def _extend_entity_times(graph: KnowledgeGraph, fact) -> None:
    times = [value for value in [fact.time, fact.time_start, fact.time_end] if value]
    if not times:
        return

    for entity_id in {fact.subject_id, fact.object_id}:
        entity = graph.entity_by_id(entity_id)
        if entity is None or entity.entity_type in {"self", "channel"}:
            continue
        start = min(filter(None, [entity.time_start, *times]))
        end = max(filter(None, [entity.time_end, *times]))
        index = graph.entities.index(entity)
        graph.entities[index] = entity.model_copy(update={"time_start": start, "time_end": end})


def preview_entities(diff: GraphDiff) -> list[Entity]:
    return [operation.entity for operation in diff.operations if isinstance(operation, AddEntityOp)]
