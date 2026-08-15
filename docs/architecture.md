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

## Mounted dropbox: what a VFS can and cannot say

Yes — a virtual filesystem is expressive enough for “a mounted Dropbox you drop documents into GraphFS.” It is not expressive enough to be GraphCal.

POSIX already has the two primitives that matter:

| GraphFS idea | VFS primitive |
|---|---|
| One blob, many arrangements | **Hard links** (same inode, many names). This is the native form of the view. |
| Submit a document | **Create + write + close** on a writable directory. Ingest on `release` (fd close), not on every `write`. |
| Drop onto a meaning | **Path**. `/inbox` is untyped ingest. `/entities/person_iu/` can add a whole-artifact mention of IU. `/channels/photos/` sets provenance. |
| Light metadata | **xattrs** (`user.graphcal.channel_id`, …) or a sidecar. Fine for ids and ratings. Bad for polygons and masks. |

A mount that is enough:

```
/inbox                         writable drop zone (ingest on close)
/blobs/{hash}                  canonical name
/channels/{id}/{artifact}      hard link
/entities/{id}/{artifact}      hard link
/time/{yyyy}/{mm}/{dd}/…       hard link
```

Views are read-only (or copy-on-write: a write allocates a new hash and a new artifact). `/inbox` is the only place a Finder drag is a structured client: bytes → blob store → `add_entity(artifact)` diff. Dropping into `/entities/person_iu/` is the same plus a mention. That is still a **client of GraphFS**, not a channel. The mount is a UI over the store.

Where the VFS runs out — stay on graph diffs and other clients:

- bbox / polygon / mask locators (no POSIX object for a region)
- proposed vs applied review
- NL statements and queries
- facts that are not “this path exists”

Those belong in chat, the annotator, or xattr-sized crumbs at most.

**FUSE vs a real tree of hard links.** You can materialize the view on disk without FUSE; inotify on a real `/inbox` is enough to prototype the drop. FUSE wins when the view is large or dynamic and you do not want to maintain millions of directory entries. WebDAV can look like a network Dropbox on more OSes, but usually cannot do real hard links, so it is a weaker expression of “one inode, many paths.”

**Dropbox-the-product** is a channel (API or their client folder), same as Instagram: it puts bytes into GraphFS, then diffs the graph. Mounting GraphFS as a dropbox is the local UX. Subscribing to dropbox.com is unrelated VFS expressiveness.

Atomic-save apps (write temp, rename over target) are the main practical snag; ingest on the final `rename`/`release`, ignore the temp. That is a FUSE implementation detail, not a missing primitive.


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

## Trust

Provenance says *where* a claim came from. Trust says *whether a human stood behind it*.

| Trust | Meaning | Example |
|---|---|---|
| **explicit** | You asserted the structure yourself | You drew a bbox; you typed a rating in the annotator |
| **approved** | A machine proposed it and you accepted the diff | Chat extraction you applied; “yes that’s IU” |
| **automatic** | Applied with no human confirmation | Detector bbox, Instagram “this account is IU”, dropbox ingest metadata |

`POST /graph/apply` does **not** imply a human. Clients must set `diff.trust`. The web UI sets `approved`. Watchers set `automatic`. Drawing a region sets `explicit` on that mention.

Default if omitted: `automatic` (under-trust, never over-trust). Approving a machine label elevates `automatic` → `approved`. Trust never downgrades.

Automatic labels are real graph data — you can query them — but they do not count as healed. An automatic bbox leaves the spatial gap in `proposed` until you approve or dismiss. Queries and the timeline should treat `[auto]` as a lower tier than user-backed labels.

Confidence (a detector score) is orthogonal: a 0.99 automatic box is still automatic.


## Graph rot and self-healing

A mounted dropbox cannot draw a bbox. Instagram watchers will not wait for you. If incompleteness is implicit, the graph fills with files nobody will ever go back to. Rot is not “we ingested too much.” Rot is **work that was never named**.

So the rule: **every incomplete ingest must open a gap.** A gap is a first-class work item (`missing_spatial_mention`, `unverified_fact`, `duplicate_entity`, `dangling_uri`, `open_interval`). Dismissing “no people in this photo” is also healing; it is negative evidence, and reconcile will not reopen it.

Ways the system can close gaps without pretending the VFS can annotate:

1. **Healing clients, same diff protocol.** A detector proposes bbox mention diffs for open `missing_spatial_mention` gaps. The one-image-at-a-time annotator is not an Instagram special case — it is the default healer for *any* open gap. Chat can close gaps too (“that’s Alice on the left”).
2. **Queue, don’t quarantine.** Staging piles rot too. Incomplete artifacts stay in the graph and on the timeline, but dimmed, and they appear in an explicit gap list. If you cannot see the hole, you will not rectify it.
3. **Propose, retry, then stop nagging.** Detectors increment `attempts`. After N ignored proposals, snooze. A better model later may reopen *open* gaps, never *dismissed* ones.
4. **Decay in the view.** Unhealed visual artifacts render dashed/dim. Confirmed spatial mentions restore full opacity. The timeline tells the truth about confidence.
5. **Compaction as a structured client.** A maintenance pass emits diffs: merge duplicate name clusters, drop mentions whose blob is gone, close `lives_in` intervals that contradict a later `moved_to`. Same apply path, provenance `channel_graphcal_healer`.
6. **Priors, not silent facts.** “This Instagram account is IU” can justify a whole-artifact mention. It does **not** close a spatial gap. Clustering unknown faces can open `duplicate_entity` gaps (“are these the same person?”) instead of minting 40 junk identities.

Self-healing is the ordinary product loop aimed at gaps: propose a diff, a client confirms or dismisses, reconcile. The dropbox is allowed to be lossy on the way in because the graph is not allowed to forget that it was.

**Now (seams)**

- Visual artifacts without bbox/polygon/mask open `missing_spatial_mention`
- A later **human-backed** spatial mention resolves the gap; automatic detections only mark it `proposed`
- Open gaps are listed in the UI and dimmed on the timeline

**Later**

- Detector client that proposes mention diffs for open gaps
- Generalized annotator bound to `/api/gaps` instead of one channel
- Compaction / entity-merge healer
- Confidence decay and snooze schedules


## What v1 implements vs defers

**Now**

- Artifact and channel entity types
- Mentions with locators (bbox, polygon, mask, text span, time range, whole artifact)
- Channel registry + provenance on diffs
- NL client = web chat; structured client = `POST /api/graph/apply`
- Fact `attributes` for ratings and similar qualifiers
- GraphFS blob store (`POST /api/artifacts`) and logical view paths
- Gaps: visual ingest without a spatial mention opens work the healer can close
- Trust tiers: `explicit` / `approved` / `automatic` on entities, facts, and mentions

**Later**

- FUSE (or materialized hard links) mount: read-only views + writable `/inbox`
- Discord / Instagram / `~/Photos` / Dropbox-the-product channel apps
- NL query path ("what do I know about IU?")
- Detectors that propose mention diffs from pixels for open gaps
- Relation geometry in the 3D view
