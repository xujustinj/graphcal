# GraphCal architecture

v1 is a chat loop that proposes graph diffs. The model below is what that loop must not paint into a corner.

Three layers:

```
Channels          Graph                 GraphFS
(ingest / query)  (identities,          (owned bytes +
                   facts, mentions)      graph-shaped views)
```

Channels are doors. The graph is identity. GraphFS is where files *live*, and how you can look at that same underlying store arranged more than one way.

## Identity vs evidence vs claims

| Concept | What it is | Example |
|---|---|---|
| **Entity** | An identity that can persist through time | You, IU, Brooklyn, a specific photo |
| **Mention** | One occurrence of an entity inside an artifact | IU's face in this JPEG, bbox `(0.2, 0.1, 0.4, 0.5)` |
| **Fact** | A claim relating identities | `self likes artifact_123` with `{rating: 0.9}` |

An entity can have **many mentions**. Mentions are not facts. A fact might be *grounded* in mentions later; it must not be overloaded with pixel coordinates.

A whole-file mention (`locator.kind = artifact`) is the legal default before any detector has run. Deep locators refine that later without splitting IU into a new entity per photo.

## GraphFS is not a channel

If Discord, Instagram, or chat stores a file *in GraphCal*, the bytes have to land on a filesystem GraphCal owns. A hotlink to an Instagram CDN is provenance, not storage. GraphFS is that owned filesystem.

It has two faces:

1. **Backing store** — content-addressed blobs on disk (`data/graphfs/blobs/{sha256}`). Canonical artifact URI: `graphfs://{sha256}`.
2. **View** — the same blob projected onto many logical paths from graph relations. No path is privileged. That was the original GraphFS point: a tree is one arrangement, the graph can project others.

```
underlying:  data/graphfs/blobs/9f2c…   (one inode, one copy)

views:       /blobs/9f2c…
             /channels/channel_ig_iu/artifact_ig_abc.jpg
             /entities/person_iu/artifact_ig_abc.jpg
             /time/2026/08/01/artifact_ig_abc.jpg
```

Those view paths are not extra copies and not a second ingest pipeline. They are a *read model* over the graph plus the blob store. A FUSE mount, later, would serve this view. Watching `~/Photos` is still a **channel**: it copies or links bytes into the blob store, then submits a graph diff. The folder watcher is not GraphFS.

Masks follow the same rule: segmentation bytes are another blob; the locator points at `graphfs://…`, never inlined pixels.

## Channels and clients

A **channel** is a named door into (and later out of) GraphCal: web chat, Discord, a Twitter follow, IU's Instagram, a `~/Photos` watcher.

A channel does not write the graph by magic. It talks through a **client**:

```
┌──────────────┐  NL client         ┌────────────┐
│ Discord #life│ ─ statements ────► │ extractor  │ ─► GraphDiff (proposed)
└──────────────┘                    └────────────┘
┌──────────────┐  structured client ┌────────────┐     ┌─────────┐
│ IU Instagram │ ─ bytes ─────────► │ GraphFS    │     │         │
│ annotator    │ ─ GraphDiff ─────► │ apply      │ ──► │  graph  │
└──────────────┘                    └────────────┘     └─────────┘
```

- **Natural-language client** — English in, extraction out. Today's web chat is this client. Queries like "when did I meet Alice?" will use the same door later.
- **Structured client** — GraphDiff in. No extractor. Used when the channel already knows the graph shape. If the diff refers to a new file, the channel puts bytes in GraphFS first, then points the artifact entity at `graphfs://{hash}`. The original URL stays on `provenance.source_ref`.

Review is a **client concern**, not a core concern:

- NL extraction is lossy → the web UI (or a Discord confirm step) proposes, then calls apply.
- An annotation app already *is* the review UI → it submits a structured diff and apply can be immediate.
- A trusted watcher may write artifact metadata (and bytes) before any human looks at it.

`review_mode` on a channel records that intent (`propose` vs `auto_apply`) for future channel runtimes. The HTTP apply endpoint still means "commit this diff."

### IU Instagram, worked example

Channel `channel_ig_iu` is a structured client with two cooperating writers.

**1. Watcher, on a new post (no human yet):**

Put the JPEG into GraphFS, then diff the graph. The CDN URL is source provenance, not `entity.uri`.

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
      "uri": "graphfs://9f2c…",
      "content_hash": "9f2c…",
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

A later vision pass can add a second mention of `person_iu` on the same artifact with `locator.kind = bbox` without touching the like fact. Same entity, many mentions. The file still has one blob and several view paths.

## Provenance

Every diff, fact, and mention should be able to say **which channel** produced it and **whether a human or an extractor** was in the loop. That is how a Discord sentence and an Instagram JPEG stay distinguishable after they land in one graph. GraphFS does not appear here as a channel; it is the store the Instagram JPEG was written into.

## What v1 implements vs defers

**Now**

- Artifact and channel entity types
- Mentions with locators (bbox, polygon, mask, text span, time range, whole artifact)
- Channel registry + provenance on diffs
- NL client = web chat; structured client = `POST /api/graph/apply`
- Fact `attributes` for ratings and similar qualifiers
- GraphFS blob store (`POST /api/artifacts`) and logical view paths

**Later**

- FUSE (or similar) mount of the GraphFS view
- Discord / Instagram / `~/Photos` channel apps
- NL query path ("what do I know about IU?")
- Detectors that propose mention diffs from pixels
- Relation geometry in the 3D view
