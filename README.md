# Redmond: Transit vs Driving Heat Map

An interactive heat map showing **how much longer public transit takes than
driving** to reach points across Redmond, WA — from any start location, at any
departure time. Fully self-hosted and free: no paid map APIs.

## What it does

- Pick a **start location** (click the map) and a **departure time**.
- The app lays a grid over Redmond and, for every cell, computes a **transit**
  travel time and a **driving** travel time from your start point.
- Each cell is colored by either the **ratio** (transit ÷ driving) or the
  **difference** (transit − driving, in minutes) — toggleable live.
- Green = transit is competitive; red = transit is far slower; purple = no
  transit route reaches that cell at all.

## Architecture

```
┌─────────────┐     POST /api/heatmap      ┌──────────────┐   GraphQL   ┌─────────────┐
│  React +    │ ─────────────────────────► │  FastAPI      │ ──────────► │ OpenTrip-   │
│  MapLibre   │ ◄───────── GeoJSON ──────── │  backend      │ ◄────────── │ Planner 2.6 │
│  (:5174)    │                             │  (:8799)      │  durations  │  (:8080)    │
└─────────────┘                             └──────────────┘             └─────────────┘
                                                                          OSM + GTFS graph
```

- **OpenTripPlanner 2.6** (Java) routes both transit and driving from one graph
  built from OpenStreetMap + GTFS transit feeds.
- **FastAPI** generates the grid, fans out async queries to OTP (24 concurrent),
  caches results in SQLite, and returns GeoJSON with per-cell metrics.
- **React + MapLibre GL** renders the colored grid over a free CARTO basemap.

## Data sources

| Data | Source | Notes |
|------|--------|-------|
| Street network | [Geofabrik Washington OSM extract](https://download.geofabrik.de/north-america/us/washington-latest.osm.pbf) | metro-wide so origins anywhere route correctly |
| Bus / ST Express | King County Metro GTFS (regional; includes Sound Transit express + Seattle streetcar) | |
| Light rail (2 Line to Redmond) | Sound Transit GTFS | |

## Prerequisites

- **Java 21** (Temurin) — for OTP
- **Python 3.11+** — for the backend
- **Node 18+** — for the frontend

## Setup (one time)

The large data files (OSM extract, GTFS feeds, OTP jar, built graph) are **not**
in git — you download and build them locally. It's ~520 MB of downloads plus a
~3-minute graph build.

### Windows (PowerShell)

```powershell
scripts\fetch-data.ps1                 # downloads OSM + GTFS + OTP jar into otp/  (~520 MB)
scripts\build-graph.ps1                # builds otp\graph.obj  (~3 min)

python -m venv backend\.venv           # backend deps
backend\.venv\Scripts\python -m pip install -r backend\requirements.txt

cd frontend; npm install; cd ..        # frontend deps
```

### macOS / Linux

```bash
bash scripts/fetch-data.sh             # downloads OSM + GTFS + OTP jar into otp/
java -Xmx16g -jar otp/otp-2.6.0-shaded.jar --build --save otp   # build graph (~3 min)

python3 -m venv backend/.venv          # backend deps
backend/.venv/bin/python -m pip install -r backend/requirements.txt

cd frontend && npm install && cd ..     # frontend deps
```

OTP **auto-detects** the `.pbf` and GTFS `.zip` files placed in `otp/` — there
are no machine-specific paths in the config, so a fresh clone builds anywhere.

## Run

### Windows

```powershell
scripts\start-all.ps1        # opens 3 windows: OTP, backend, frontend
```

### macOS / Linux (three terminals)

```bash
java -Xmx8g -jar otp/otp-2.6.0-shaded.jar --load otp                              # :8080
backend/.venv/bin/python -m uvicorn main:app --app-dir backend --port 8799        # :8799
cd frontend && npm run dev                                                        # :5174
```

OTP needs ~30–60 s to load the graph, then open **http://localhost:5174**.

## Important caveat: driving is free-flow

Self-hosted routing engines don't model live traffic, so **driving times are
free-flow** (optimistic, especially at rush hour). Transit *does* vary by
departure time (real schedules). To keep rush-hour comparisons honest, use the
**congestion factor** slider — it multiplies driving times (e.g. 1.4× for a
typical AM peak) before computing the ratio/difference.

If you ever need true traffic-aware driving, that's the one thing only a paid
API (Google/Azure) provides; the backend is structured so a traffic-aware
driving provider could be added behind `otp_client.py` without touching the rest.

## Tuning

- **Grid cell size** (50–2000 m): use the slider or type an exact value in the
  number box. Finer = smoother map but more OTP queries. A poster-resolution run
  (e.g. 100 m ≈ 12k cells) can take a few minutes; results are cached per
  (origin, date, time, cell) in `backend/cache.db`, so re-running is instant.
- **Color scale auto-fits** the current map's data range — the red end is pinned
  to the biggest ratio / difference actually present, so you always get the full
  green→red spread instead of clipping at a fixed cap. (Note: the scale is
  relative to each map, so two maps aren't directly comparable by color alone.)

## Project layout

```
otp/         OTP jar, build/router config, OSM+GTFS data, built graph.obj  (data gitignored)
backend/     FastAPI app: grid.py, otp_client.py, cache.py, main.py, requirements.txt
frontend/    React + MapLibre (Vite)
scripts/     fetch-data, build-graph, run-otp, run-backend, start-all
HANDOFF.md   architecture deep-dive + extension ideas (start here to extend)
CLAUDE.md    repo context for Claude Code
```

See **[HANDOFF.md](HANDOFF.md)** to extend the project (with or without Claude Code).
