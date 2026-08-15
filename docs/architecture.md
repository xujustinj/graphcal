# GraphCal architecture

v1 is a chat loop that proposes graph diffs. The model below is what that loop must not paint into a corner.

GraphCal's core only understands three things: **identities**, **evidence**, and **diffs**. Everything else — chat, Discord, Instagram, a photo folder — is a **channel** talking through a **client**.

## Identity vs evidence vs claims

| Concept | What it is | Example |
|---|---|---|
| **Entity** | An identity that can persist through time | You, IU, Brooklyn, a specific photo |
| **Mention** | One occurrence of an entity inside an artifact | IU's face in this JPEG, bbox `(0.2, 0.1, 0.4, 0.5)` |
| **Fact** | A claim relating identities | `self likes artifact_123` with `{rating: 0.9}` |

An entity can have **many mentions**. Mentions are not facts. A fact might be *grounded* in mentions later; it must not be overloaded with pixel coordinates.

This is why GraphFS existed. Files are not a folder tree. They are **artifact entities** — vertices that other identities can be mentioned *inside*. GraphFS v1 was an indexer that turned a directory into file vertices plus metadata edges. That indexer is not required for product v1. The graph must still be able to receive the same writes:

1. `add_entity` with `entity_type: artifact` (uri, media type, hash)
2. optional file metadata as facts (`has_file_size`, `is_taken_at_time`, …)
3. later, `add_mention` with a bbox / polygon / mask / text span / time range

A whole-file mention (`locator.kind = artifact`) is the legal default before any detector has run. Deep locators refine that later without splitting IU into a new entity per photo.

## Artifacts (GraphFS, later)

An artifact is an entity with media coordinates:

- `uri` — `file://`, `https://`, object storage, Discord CDN, …
- `media_type` — `image/jpeg`, `application/pdf`, …
- `content_hash` — stable identity if the file moves

GraphFS becomes a **filesystem channel** whose structured client watches a mount and emits those diffs. It does not need to be a FUSE filesystem. The graph, not the directory tree, is the index.

Masks should not be inlined as pixel arrays. A segmentation mask is itself an artifact (or a uri on the locator) that points at mask bytes.

## Channels and clients

A **channel** is a named door into (and later out of) GraphCal: web chat, Discord, a Twitter follow, IU's Instagram, `~/Photos`.

A channel does not write the graph by magic. It is connected by a **client**:

```
┌─────────────┐     NL client      ┌──────────────┐
│ Discord #life│ ─ statements ───► │ extractor    │ ─► GraphDiff (proposed)
└─────────────┘                    └──────────────┘
┌─────────────┐  structured client ┌──────────────┐
│ IU Instagram │ ─ GraphDiff ────► │ apply        │ ─► graph
│ annotator    │                   └──────────────┘
└─────────────┘
```

- **Natural-language client** — English in, extraction out. Today's web chat is this client. Queries like "when did I meet Alice?" will use the same door later.
- **Structured client** — GraphDiff in. No extractor. Used when the channel already knows the graph shape.

Review is a **client concern**, not a core concern:

- NL extraction is lossy → the web UI (or a Discord confirm step) proposes, then calls apply.
- An annotation app already *is* the review UI → it submits a structured diff and apply can be immediate.
- A trusted watcher (new Instagram post, new file on disk) may write initial artifact metadata before any human looks at it.

`review_mode` on a channel records that intent (`propose` vs `auto_apply`) for future channel runtimes. The HTTP apply endpoint still means "commit this diff."

### IU Instagram, worked example

Channel `channel_ig_iu` is a structured client with two cooperating writers.

**1. Watcher, on a new post (no human yet):**

```json
{
  "summary": "IU posted a new Instagram image",
  "provenance": {
    "channel_id": "channel_ig_iu",
    "client_kind": "structured",
    "source_ref": "https://instagram.com/p/…"
  },
  "operations": [
    {"op": "add_entity", "entity": {
      "id": "artifact_ig_abc",
      "entity_type": "artifact",
      "name": "IU Instagram 2026-08-01",
      "uri": "https://…/abc.jpg",
      "media_type": "image/jpeg",
      "time_start": "2026-08-01"
    }},
    {"op": "add_mention", "mention": {
      "id": "mention_1",
      "entity_id": "person_iu",
      "artifact_id": "artifact_ig_abc",
      "locator": {"kind": "artifact"}
    }}
  ]
}
```

**2. Annotation app, one image at a time:**

The app reads pending artifacts from this channel, asks "how much do you like this?", and submits:

```json
{
  "summary": "You rated IU's post 0.9",
  "provenance": {"channel_id": "channel_ig_iu", "client_kind": "structured"},
  "operations": [
    {"op": "add_fact", "fact": {
      "id": "fact_like_1",
      "subject_id": "self",
      "predicate": "likes",
      "object_id": "artifact_ig_abc",
      "attributes": {"rating": 0.9}
    }}
  ]
}
```

A later vision pass can add a second mention of `person_iu` on the same artifact with `locator.kind = bbox` without touching the like fact. Same entity, many mentions.

## Provenance

Every diff, fact, and mention should be able to say **which channel** produced it and **whether a human or an extractor** was in the loop. That is how a Discord sentence, an Instagram JPEG, and a GraphFS file stay distinguishable after they land in one graph.

## What v1 implements vs defers

**Now**

- Artifact and channel entity types
- Mentions with locators (bbox, polygon, mask, text span, time range, whole artifact)
- Channel registry + provenance on diffs
- NL client = web chat; structured client = `POST /api/graph/apply`
- Fact `attributes` for ratings and similar qualifiers

**Later**

- GraphFS directory watcher
- Discord / Instagram / Twitter channel apps
- NL query path ("what do I know about IU?")
- Detectors that propose mention diffs from pixels
- Relation geometry in the 3D view
