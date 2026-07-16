# CLAUDE.md — repo context for Claude Code

This file orients Claude Code (and any AI assistant) working in this repo. For a
human-oriented deep dive and extension ideas, see **HANDOFF.md**.

## What this is

A self-hosted heat map comparing **public-transit** vs **driving** travel times
to points across Redmond, WA, from a user-chosen origin and departure time. No
paid map APIs — everything runs locally.

## Architecture (3 processes)

```
React + MapLibre (:5174)  ──POST /api/heatmap──►  FastAPI (:8799)  ──GraphQL──►  OpenTripPlanner 2.6 (:8080)
      frontend/                                      backend/                       otp/ (OSM + GTFS graph)
```

- **OpenTripPlanner 2.6** (`otp/`): one Java engine routing BOTH transit and
  driving from a graph built from OSM + GTFS. GraphQL endpoint:
  `POST http://localhost:8080/otp/gtfs/v1`. The legacy REST `/plan` API is OFF —
  always use GraphQL.
- **FastAPI backend** (`backend/`): generates a grid over Redmond, fans out async
  OTP queries (transit + car per cell, 24 concurrent), caches in SQLite, returns
  GeoJSON with per-cell `transit_min`, `drive_min`, `ratio`, `diff_min`, `status`.
- **React frontend** (`frontend/`): MapLibre GL map, colored grid, controls, legend.

## Key files

| File | Purpose |
|------|---------|
| `backend/main.py` | FastAPI app, `/api/heatmap` orchestration, metric/stats computation |
| `backend/grid.py` | Redmond bbox + grid generation (`REDMOND_BBOX`, `build_grid`) |
| `backend/otp_client.py` | OTP GraphQL `plan` query, transit/car mode sets |
| `backend/cache.py` | SQLite duration cache keyed by (origin, date, time, cell, mode) |
| `frontend/src/App.jsx` | Map, controls, compute/clear, state |
| `frontend/src/colors.js` | Auto-fit color scales (domain from API stats) |
| `frontend/src/Legend.jsx` | Dynamic legend |
| `otp/build-config.json` | OSM + GTFS feed sources (RELATIVE paths — see gotchas) |

## Run it

```powershell
# One-time: scripts\fetch-data.ps1 ; scripts\build-graph.ps1 ; install backend+frontend deps
scripts\start-all.ps1        # OTP + backend + frontend
```
Then open http://localhost:5174. OTP takes ~30–60 s to load the graph.

Ports: OTP `8080`, backend `8799`, frontend `5174`. The Vite dev server proxies
`/api` → `8799` (see `frontend/vite.config.js`).

## Conventions & gotchas

- **OTP config paths are RELATIVE** to `otp/` (e.g. `"source": "king_county_metro.zip"`).
  Do NOT hardcode absolute paths — it breaks portability. The data files live in
  `otp/` and are gitignored; `scripts/fetch-data.*` downloads them there.
- **OTP does not auto-detect GTFS** zips — they must be listed in
  `build-config.json` under `transitFeeds`. OSM is auto-detected but we list it too.
- **Driving is free-flow** (no live traffic). The frontend `congestion_factor`
  slider multiplies driving time. A traffic-aware provider (Google/Azure) would
  slot in behind `otp_client.py` — keep that seam clean.
- **Color scale auto-fits** each map's data range (`domainFor` in `App.jsx`,
  `colors.js`). It is NOT a fixed scale; two maps aren't color-comparable.
- **Python 3.14**: keep backend deps to pure-Python / wheel-available packages
  (fastapi, uvicorn, httpx). Avoid adding heavy compiled geo libs unless wheels exist.
- After editing `backend/*.py`, the backend runs with `--reload`, so it restarts
  automatically. After editing OTP config or data, re-run `scripts\build-graph.ps1`
  and restart OTP.
- `backend/cache.db` persists results; delete it to force fresh OTP queries.

## Verifying changes

- Backend: `curl` / Invoke-RestMethod against `POST /api/heatmap` with a small
  `cell_meters` (e.g. 1000) for a fast round trip; check `meta.stats`.
- OTP directly: `POST http://localhost:8080/otp/gtfs/v1` with a GraphQL `plan`
  query (see `otp_client.py` for the exact shape).
- Frontend: `cd frontend; npm run dev`, open :5174, click Compute.
