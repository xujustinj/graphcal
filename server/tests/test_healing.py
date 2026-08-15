from __future__ import annotations

from app.models.diff import AddEntityOp, AddMentionOp, GraphDiff, UpdateGapOp
from app.models.gap import gap_id
from app.models.graph import Entity, KnowledgeGraph
from app.models.locator import ArtifactLocator, BBoxLocator
from app.models.mention import Mention
from app.services.diff_apply import apply_diff


def _photo(artifact_id: str = "artifact_photo") -> Entity:
    return Entity(
        id=artifact_id,
        entity_type="artifact",
        name="Dropped photo",
        uri="graphfs://abc",
        content_hash="abc",
        media_type="image/jpeg",
    )


def test_visual_ingest_without_bbox_opens_a_gap() -> None:
    graph = apply_diff(
        KnowledgeGraph.empty(),
        GraphDiff(summary="Drop a photo", operations=[AddEntityOp(entity=_photo())]),
    )
    opened = graph.gap_by_id(gap_id("missing_spatial_mention", "artifact_photo"))
    assert opened is not None
    assert opened.status == "open"
    assert graph.open_gaps() == [opened]


def test_whole_artifact_mention_does_not_close_spatial_gap() -> None:
    graph = apply_diff(
        KnowledgeGraph.empty(),
        GraphDiff(
            summary="Photo of Alice, no bbox",
            operations=[
                AddEntityOp(entity=Entity(id="person_alice", entity_type="person", name="Alice")),
                AddEntityOp(entity=_photo()),
                AddMentionOp(
                    mention=Mention(
                        id="mention_whole",
                        entity_id="person_alice",
                        artifact_id="artifact_photo",
                        locator=ArtifactLocator(),
                    )
                ),
            ],
        ),
    )
    gap = graph.gap_by_id(gap_id("missing_spatial_mention", "artifact_photo"))
    assert gap is not None
    assert gap.status == "open"


def test_bbox_mention_resolves_spatial_gap() -> None:
    graph = apply_diff(
        KnowledgeGraph.empty(),
        GraphDiff(summary="Drop a photo", operations=[AddEntityOp(entity=_photo())]),
    )
    healed = apply_diff(
        graph,
        GraphDiff(
            summary="Alice's face",
            operations=[
                AddEntityOp(entity=Entity(id="person_alice", entity_type="person", name="Alice")),
                AddMentionOp(
                    mention=Mention(
                        id="mention_face",
                        entity_id="person_alice",
                        artifact_id="artifact_photo",
                        locator=BBoxLocator(x=0.1, y=0.1, width=0.2, height=0.2),
                    )
                ),
            ],
        ),
    )
    gap = healed.gap_by_id(gap_id("missing_spatial_mention", "artifact_photo"))
    assert gap is not None
    assert gap.status == "resolved"
    assert gap.resolved_by == "mention_face"
    assert healed.open_gaps() == []


def test_dismissed_spatial_gap_is_not_reopened() -> None:
    graph = apply_diff(
        KnowledgeGraph.empty(),
        GraphDiff(summary="Drop a photo", operations=[AddEntityOp(entity=_photo())]),
    )
    gap = graph.gap_by_id(gap_id("missing_spatial_mention", "artifact_photo"))
    assert gap is not None
    dismissed = apply_diff(
        graph,
        GraphDiff(
            summary="No people in this photo",
            operations=[UpdateGapOp(gap_id=gap.id, status="dismissed")],
        ),
    )
    still = dismissed.gap_by_id(gap.id)
    assert still is not None
    assert still.status == "dismissed"
    assert dismissed.open_gaps() == []
