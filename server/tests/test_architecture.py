from __future__ import annotations

from pathlib import Path

import pytest

from app.models.channel import WEB_CHAT_CHANNEL_ID, Channel
from app.models.diff import (
    AddChannelOp,
    AddEntityOp,
    AddFactOp,
    AddMentionOp,
    GraphDiff,
)
from app.models.graph import Entity, Fact, KnowledgeGraph
from app.models.locator import ArtifactLocator, BBoxLocator
from app.models.mention import Mention
from app.models.provenance import Provenance
from app.services.diff_apply import DiffApplyError, apply_diff


def test_empty_graph_seeds_web_chat_channel() -> None:
    graph = KnowledgeGraph.empty()
    assert graph.entity_by_id("self") is not None
    assert graph.channel_by_id(WEB_CHAT_CHANNEL_ID) is not None
    assert graph.entity_by_id(WEB_CHAT_CHANNEL_ID).entity_type == "channel"


def test_same_entity_can_have_many_mentions_in_one_artifact() -> None:
    graph = KnowledgeGraph.empty()
    diff = GraphDiff(
        summary="IU appears twice in one photo",
        provenance=Provenance(channel_id="channel_ig_iu", client_kind="structured"),
        operations=[
            AddChannelOp(
                channel=Channel(
                    id="channel_ig_iu",
                    name="IU Instagram",
                    kind="instagram_user",
                    client_kind="structured",
                    review_mode="auto_apply",
                    config={"username": "dlwlrma"},
                )
            ),
            AddEntityOp(
                entity=Entity(id="person_iu", entity_type="person", name="IU"),
            ),
                AddEntityOp(
                    entity=Entity(
                        id="artifact_ig_abc",
                        entity_type="artifact",
                        name="IU Instagram post",
                        uri="graphfs://9f2cabc",
                        content_hash="9f2cabc",
                        media_type="image/jpeg",
                        time_start="2026-08-01",
                    )
                ),
            AddMentionOp(
                mention=Mention(
                    id="mention_whole",
                    entity_id="person_iu",
                    artifact_id="artifact_ig_abc",
                    locator=ArtifactLocator(),
                )
            ),
            AddMentionOp(
                mention=Mention(
                    id="mention_face",
                    entity_id="person_iu",
                    artifact_id="artifact_ig_abc",
                    locator=BBoxLocator(x=0.2, y=0.1, width=0.3, height=0.4),
                )
            ),
        ],
    )

    updated = apply_diff(graph, diff)
    mentions = updated.mentions_of_entity("person_iu")
    assert len(mentions) == 2
    assert {mention.locator.kind for mention in mentions} == {"artifact", "bbox"}
    assert updated.mentions_in_artifact("artifact_ig_abc") == mentions
    assert mentions[0].provenance is not None
    assert mentions[0].provenance.channel_id == "channel_ig_iu"


def test_instagram_annotation_writes_like_as_structured_diff() -> None:
    graph = apply_diff(
        KnowledgeGraph.empty(),
        GraphDiff(
            summary="Watcher ingested a post",
            provenance=Provenance(
                channel_id="channel_ig_iu",
                client_kind="structured",
                source_ref="https://instagram.com/p/abc",
            ),
            operations=[
                AddChannelOp(
                    channel=Channel(
                        id="channel_ig_iu",
                        name="IU Instagram",
                        kind="instagram_user",
                        client_kind="structured",
                        review_mode="auto_apply",
                    )
                ),
                AddEntityOp(
                    entity=Entity(
                        id="artifact_ig_abc",
                        entity_type="artifact",
                        name="IU Instagram post",
                        uri="graphfs://9f2cabc",
                        content_hash="9f2cabc",
                        media_type="image/jpeg",
                    )
                ),
            ],
        ),
    )

    annotated = apply_diff(
        graph,
        GraphDiff(
            summary="You rated the post 0.9",
            provenance=Provenance(channel_id="channel_ig_iu", client_kind="structured"),
            operations=[
                AddFactOp(
                    fact=Fact(
                        id="fact_like_1",
                        subject_id="self",
                        predicate="likes",
                        object_id="artifact_ig_abc",
                        attributes={"rating": 0.9},
                    )
                )
            ],
        ),
    )

    like = annotated.facts_for_entity("artifact_ig_abc")[0]
    assert like.predicate == "likes"
    assert like.attributes == {"rating": 0.9}
    assert like.provenance is not None
    assert like.provenance.channel_id == "channel_ig_iu"


def test_mention_requires_artifact_entity() -> None:
    graph = KnowledgeGraph.empty()
    diff = GraphDiff(
        summary="Invalid mention target",
        operations=[
            AddEntityOp(entity=Entity(id="person_alice", entity_type="person", name="Alice")),
            AddMentionOp(
                mention=Mention(
                    id="mention_bad",
                    entity_id="self",
                    artifact_id="person_alice",
                    locator=ArtifactLocator(),
                )
            ),
        ],
    )
    with pytest.raises(DiffApplyError, match="artifact"):
        apply_diff(graph, diff)


def test_old_graph_json_gains_default_channel(tmp_path: Path) -> None:
    payload = '{"entities":[{"id":"self","entity_type":"self","name":"Me"}],"facts":[],"messages":[]}'
    path = tmp_path / "graph.json"
    path.write_text(payload)
    graph = KnowledgeGraph.model_validate_json(path.read_text()).ensure_defaults()
    assert graph.channel_by_id(WEB_CHAT_CHANNEL_ID) is not None
    assert graph.mentions == []
