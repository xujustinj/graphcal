from __future__ import annotations

import pytest

from app.models.diff import AddEntityOp, AddFactOp, GraphDiff, SetTrustOp
from app.models.graph import Entity, Fact, KnowledgeGraph
from app.services.diff_apply import DiffApplyError, apply_diff


def test_user_apply_elevates_automatic_extraction() -> None:
    graph = apply_diff(
        KnowledgeGraph.empty(),
        GraphDiff(
            summary="You met Alice",
            trust="approved",
            operations=[
                AddEntityOp(entity=Entity(id="person_alice", entity_type="person", name="Alice")),
                AddFactOp(
                    fact=Fact(
                        id="fact_met",
                        subject_id="self",
                        predicate="met",
                        object_id="person_alice",
                        trust="automatic",
                    )
                ),
            ],
        ),
    )
    assert graph.entity_by_id("person_alice").trust == "approved"
    assert graph.fact_by_id("fact_met").trust == "approved"


def test_cannot_downgrade_trust() -> None:
    graph = apply_diff(
        KnowledgeGraph.empty(),
        GraphDiff(
            summary="Explicit person",
            trust="explicit",
            operations=[
                AddEntityOp(entity=Entity(id="person_alice", entity_type="person", name="Alice")),
            ],
        ),
    )
    with pytest.raises(DiffApplyError, match="downgrade"):
        apply_diff(
            graph,
            GraphDiff(
                summary="Nope",
                operations=[
                    SetTrustOp(target="entity", target_id="person_alice", trust="automatic"),
                ],
            ),
        )
