from __future__ import annotations

from ..models.gap import Gap, GapKind, gap_id
from ..models.graph import Entity, KnowledgeGraph
from ..models.provenance import Provenance
from ..models.trust import is_human_backed

SPATIAL_LOCATOR_KINDS = {"bbox", "polygon", "mask", "spatiotemporal"}


def reconcile_gaps(graph: KnowledgeGraph, provenance: Provenance | None = None) -> None:
    """Open or close derived gaps after a diff. Dismissals are never auto-reopened."""

    for entity in list(graph.entities):
        if not _is_visual_artifact(entity):
            continue
        _reconcile_spatial_mention_gap(graph, entity, provenance)


def _reconcile_spatial_mention_gap(
    graph: KnowledgeGraph, entity: Entity, provenance: Provenance | None
) -> None:
    kind: GapKind = "missing_spatial_mention"
    existing = graph.gap_by_id(gap_id(kind, entity.id))
    spatial = [
        mention
        for mention in graph.mentions_in_artifact(entity.id)
        if mention.locator.kind in SPATIAL_LOCATOR_KINDS
    ]

    trusted = [mention for mention in spatial if is_human_backed(mention.trust)]
    automatic = [mention for mention in spatial if not is_human_backed(mention.trust)]

    if trusted:
        if existing and existing.status in {"open", "proposed", "snoozed"}:
            index = graph.gaps.index(existing)
            graph.gaps[index] = existing.model_copy(
                update={"status": "resolved", "resolved_by": trusted[0].id}
            )
        return

    if automatic:
        mention = automatic[0]
        if existing and existing.status == "dismissed":
            return
        payload = {
            "status": "proposed",
            "resolved_by": mention.id,
            "detail": "Automatic detection needs user approval",
        }
        if existing is None:
            graph.gaps.append(
                Gap(
                    id=gap_id(kind, entity.id),
                    kind=kind,
                    subject_id=entity.id,
                    provenance=provenance,
                    **payload,
                )
            )
        elif existing.status in {"open", "proposed", "snoozed"}:
            index = graph.gaps.index(existing)
            graph.gaps[index] = existing.model_copy(update=payload)
        return

    if existing is None:
        graph.gaps.append(
            Gap(
                id=gap_id(kind, entity.id),
                kind=kind,
                subject_id=entity.id,
                status="open",
                detail="Visual artifact has no bbox, polygon, or mask mention",
                provenance=provenance,
            )
        )
        return

    if existing.status == "dismissed":
        return


def _is_visual_artifact(entity: Entity) -> bool:
    if entity.entity_type != "artifact":
        return False
    media_type = (entity.media_type or "").lower()
    return media_type.startswith("image/") or media_type.startswith("video/")
