# GraphCal

GraphCal is an egocentric temporal knowledge graph for one person's life. You chat in plain language; an extractor proposes structured diffs; you accept them into a graph visualized as a 3D timeline with you at the center.

## Core UX

1. **Chat** — type statements about your life
2. **Extract** — the model proposes a diff to your personal knowledge graph
3. **Review** — accept or dismiss the proposed changes
4. **Timeline** — entities appear as lines through time, with you at the center
5. **Focus** — click an entity to inspect everything known about them

Time is one axis in 3D space. Relations are still evolving; focused entities currently show dashed cross-links at fact timestamps.

## Stack

- **Server**: FastAPI, JSON file storage, OpenAI extraction (heuristic fallback without an API key)
- **Client**: React, Vite, React Three Fiber

## Run locally

```bash
# Terminal 1 — API
python -m venv .venv
source .venv/bin/activate
pip install -r server/requirements.txt
python server/run.py

# Terminal 2 — Web UI
cd client
npm install
npm run dev
```

Open http://localhost:5173

Optional: copy `.env.example` to `.env` and set `OPENAI_API_KEY` for richer extraction.

## Example statements

- `I met Alice in 2023`
- `I work at Acme Corp since 2024-01-15`
- `I moved to Brooklyn last year`

Without an API key, a small heuristic extractor handles a few patterns so you can still demo the loop.

## Architecture notes

This branch is a deliberate fresh start from the original project vision commit. The old GraphFS prototype remains in git history on `main`.

The product goal is personal PMF: optimize for a single user experience before generalizing storage, sync, or relation rendering.

GraphFS is **not** a channel. Channels ingest; GraphFS is the owned blob store plus graph-shaped views. Incomplete ingest opens **gaps**. Automatic detections are stored at lower **trust** than user-approved or explicit labels and do not count as healed until you approve them. See [docs/architecture.md](docs/architecture.md).
