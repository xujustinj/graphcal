from __future__ import annotations

from ..models.diff import AddEntityOp, AddFactOp, GraphDiff, UpdateEntityOp
from ..models.graph import Entity, KnowledgeGraph


class DiffApplyError(ValueError):
    pass


def apply_diff(graph: KnowledgeGraph, diff: GraphDiff) -> KnowledgeGraph:
    updated = graph.model_copy(deep=True)
    pending_ids: set[str] = {entity.id for entity in updated.entities}

    for operation in diff.operations:
        if isinstance(operation, AddEntityOp):
            entity = operation.entity
            if entity.id in pending_ids:
                raise DiffApplyError(f"Entity already exists: {entity.id}")
            if entity.entity_type == "self" and any(
                existing.entity_type == "self" for existing in updated.entities
            ):
                raise DiffApplyError("Cannot add a second self entity")
            updated.entities.append(entity)
            pending_ids.add(entity.id)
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
            fact = operation.fact
            if fact.subject_id not in pending_ids:
                raise DiffApplyError(f"Unknown subject entity: {fact.subject_id}")
            if fact.object_id not in pending_ids:
                raise DiffApplyError(f"Unknown object entity: {fact.object_id}")
            if any(existing.id == fact.id for existing in updated.facts):
                raise DiffApplyError(f"Fact already exists: {fact.id}")
            updated.facts.append(fact)
            _extend_entity_times(updated, fact)
            continue

    return updated


def _extend_entity_times(graph: KnowledgeGraph, fact) -> None:
    times = [value for value in [fact.time, fact.time_start, fact.time_end] if value]
    if not times:
        return

    for entity_id in {fact.subject_id, fact.object_id}:
        entity = graph.entity_by_id(entity_id)
        if entity is None or entity.entity_type == "self":
            continue
        start = min(filter(None, [entity.time_start, *times]))
        end = max(filter(None, [entity.time_end, *times]))
        index = graph.entities.index(entity)
        graph.entities[index] = entity.model_copy(update={"time_start": start, "time_end": end})


def preview_entities(diff: GraphDiff) -> list[Entity]:
    return [operation.entity for operation in diff.operations if isinstance(operation, AddEntityOp)]
