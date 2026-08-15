from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from openai import OpenAI

from ..config import OPENAI_API_KEY, OPENAI_MODEL
from ..models.channel import WEB_CHAT_CHANNEL_ID
from ..models.diff import AddEntityOp, AddFactOp, GraphDiff, UpdateEntityOp
from ..models.graph import Entity, Fact, KnowledgeGraph, new_id
from ..models.provenance import Provenance

EXTRACTION_SYSTEM = """You extract personal knowledge into an egocentric temporal knowledge graph.

Rules:
- The user is always entity id "self" with entity_type "self".
- Only propose facts grounded in the new user statement.
- Reuse existing entity ids when the statement refers to someone or something already in the graph.
- Create new entities only when needed. Use lowercase snake_case ids like person_alice.
- Predicates are short snake_case verbs or phrases, e.g. works_at, lives_in, met, attended, knows.
- Include ISO-8601 dates (YYYY-MM-DD) when time is explicit or strongly implied.
- Prefer add_entity + add_fact operations. Use update_entity only to extend known time bounds or notes.
- Do not invent artifacts or mentions unless the statement is clearly about a document, image, or file.
- Return JSON matching the schema exactly.
"""


def extract_diff(
    graph: KnowledgeGraph, message: str, *, channel_id: str = WEB_CHAT_CHANNEL_ID
) -> GraphDiff:
    if OPENAI_API_KEY:
        diff = _extract_with_openai(graph, message)
    else:
        diff = _extract_with_heuristics(graph, message)
    return _with_nl_provenance(diff, channel_id)


def _with_nl_provenance(diff: GraphDiff, channel_id: str) -> GraphDiff:
    if diff.provenance is not None:
        return diff
    return diff.model_copy(
        update={
            "provenance": Provenance(
                channel_id=channel_id,
                client_kind="natural_language",
            )
        }
    )


def _extract_with_openai(graph: KnowledgeGraph, message: str) -> GraphDiff:
    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": EXTRACTION_SYSTEM},
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "current_graph": {
                            "entities": [entity.model_dump() for entity in graph.entities],
                            "facts": [fact.model_dump() for fact in graph.facts],
                            "mentions": [mention.model_dump() for mention in graph.mentions],
                            "channels": [
                                {"id": channel.id, "name": channel.name, "kind": channel.kind}
                                for channel in graph.channels
                            ],
                        },
                        "new_statement": message,
                        "response_schema": GraphDiff.model_json_schema(),
                    },
                    indent=2,
                ),
            },
        ],
    )
    payload = response.choices[0].message.content or "{}"
    return GraphDiff.model_validate_json(payload)


def _extract_with_heuristics(graph: KnowledgeGraph, message: str) -> GraphDiff:
    operations: list[AddEntityOp | AddFactOp | UpdateEntityOp] = []

    person_match = re.search(r"\bmet\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b", message)
    if person_match:
        person_name = person_match.group(1).strip()
        existing = graph.entity_by_name(person_name)
        person_id = existing.id if existing else new_id("person")
        if existing is None:
            operations.append(
                AddEntityOp(
                    entity=Entity(
                        id=person_id,
                        entity_type="person",
                        name=person_name,
                    )
                )
            )
        date = _guess_date(message)
        operations.append(
            AddFactOp(
                fact=Fact(
                    id=new_id("fact"),
                    subject_id="self",
                    predicate="met",
                    object_id=person_id,
                    time=date,
                    source_message=message,
                )
            )
        )
        return GraphDiff(
            summary=f"You met {person_name}" + (f" on {date}" if date else ""),
            operations=operations,
        )

    works_match = re.search(
        r"\b(?:work(?:s|ed)? at|joined)\s+([A-Z][A-Za-z0-9&\s]+?)(?:\.|,|$|\s+(?:in|on|since))",
        message,
        re.IGNORECASE,
    )
    if works_match:
        org_name = works_match.group(1).strip()
        existing = graph.entity_by_name(org_name)
        org_id = existing.id if existing else new_id("org")
        if existing is None:
            operations.append(
                AddEntityOp(
                    entity=Entity(
                        id=org_id,
                        entity_type="organization",
                        name=org_name,
                    )
                )
            )
        date = _guess_date(message)
        operations.append(
            AddFactOp(
                fact=Fact(
                    id=new_id("fact"),
                    subject_id="self",
                    predicate="works_at",
                    object_id=org_id,
                    time_start=date,
                    source_message=message,
                )
            )
        )
        return GraphDiff(
            summary=f"You work at {org_name}",
            operations=operations,
        )

    lives_match = re.search(
        r"\b(?:live(?:s|d)? in|moved to)\s+([A-Z][A-Za-z\s,]+?)(?:\.|,|$|\s+(?:in|on|since))",
        message,
        re.IGNORECASE,
    )
    if lives_match:
        place_name = lives_match.group(1).strip()
        existing = graph.entity_by_name(place_name)
        place_id = existing.id if existing else new_id("place")
        if existing is None:
            operations.append(
                AddEntityOp(
                    entity=Entity(
                        id=place_id,
                        entity_type="place",
                        name=place_name,
                    )
                )
            )
        date = _guess_date(message)
        operations.append(
            AddFactOp(
                fact=Fact(
                    id=new_id("fact"),
                    subject_id="self",
                    predicate="lives_in",
                    object_id=place_id,
                    time_start=date,
                    source_message=message,
                )
            )
        )
        return GraphDiff(
            summary=f"You live in {place_name}",
            operations=operations,
        )

    return GraphDiff(
        summary="No structured facts extracted yet. Try mentioning a person, place, or organization with a clear relation to you.",
        operations=[],
    )


def _guess_date(message: str) -> str | None:
    iso_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", message)
    if iso_match:
        return iso_match.group(1)

    year_match = re.search(r"\b(20\d{2})\b", message)
    if year_match:
        return f"{year_match.group(1)}-01-01"

    if "today" in message.lower():
        return datetime.now(timezone.utc).date().isoformat()

    return None
