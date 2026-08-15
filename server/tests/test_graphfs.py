from __future__ import annotations

from pathlib import Path

from app.graphfs.store import BlobStore
from app.graphfs.view import view_paths
from app.models.channel import Channel
from app.models.diff import AddChannelOp, AddEntityOp, AddMentionOp, GraphDiff
from app.models.graph import Entity, KnowledgeGraph
from app.models.locator import ArtifactLocator, BBoxLocator
from app.models.mention import Mention
from app.models.provenance import Provenance
from app.services.diff_apply import apply_diff


def test_blob_store_is_content_addressed(tmp_path: Path) -> None:
    store = BlobStore(tmp_path)
    first = store.put(b"hello-graphfs", media_type="text/plain")
    second = store.put(b"hello-graphfs", media_type="text/plain")
    assert first.content_hash == second.content_hash
    assert first.uri.startswith("graphfs://")
    assert store.read(first.content_hash) == b"hello-graphfs"
    assert list(tmp_path.glob("*/*"))  # sharded as prefix/hash


def test_graphfs_view_projects_one_blob_onto_many_paths() -> None:
    graph = apply_diff(
        KnowledgeGraph.empty(),
        GraphDiff(
            summary="Instagram post stored in GraphFS",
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
        ),
    )
    artifact = graph.entity_by_id("artifact_ig_abc")
    assert artifact is not None
    paths = view_paths(graph, artifact)
    assert paths[0] == "/blobs/9f2cabc"
    assert "/channels/channel_ig_iu/artifact_ig_abc" in paths
    assert "/entities/person_iu/artifact_ig_abc" in paths
    assert "/time/2026/08/01/artifact_ig_abc" in paths
    assert paths.count("/entities/person_iu/artifact_ig_abc") == 1
