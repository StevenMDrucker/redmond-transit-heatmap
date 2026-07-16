# Handoff — Redmond Transit vs Driving Heat Map

Hey! This is a working tool that maps **how much longer transit takes than
driving** to get around Redmond, WA, from any starting point and time of day.
It's yours to extend. This doc explains how it works, how to run it, and how to
build on it — including using **Claude Code** to do the heavy lifting.

- **To just build & run it:** see [README.md](README.md).
- **Repo context for Claude Code / AI tools:** see [CLAUDE.md](CLAUDE.md).
- **To understand and extend it:** keep reading.

---

## 1. The mental model

You pick a **start location** and a **departure time**. The app tiles Redmond
into a grid and, for every cell, asks a local routing engine two questions:

1. How long to get there by **transit** (walk to stop + wait + ride + transfers + walk)?
2. How long to get there by **car**?

Then it colors each cell by either the **ratio** (transit ÷ driving) or the
**difference** (transit − driving, minutes). Green = transit is competitive,
red = transit is far slower, purple = no transit route reaches that cell.

Everything runs on your machine. No Google Maps bill.

### Three processes

```
React + MapLibre  ──POST /api/heatmap──►  FastAPI  ──GraphQL──►  OpenTripPlanner
   (:5174)                                 (:8799)                  (:8080)
   the UI                            grid + caching            the routing engine
                                                          (OSM streets + GTFS transit)
```

- **OpenTripPlanner (OTP)** is the brain: a Java engine that routes transit AND
  driving from one graph, built from OpenStreetMap (streets) + GTFS (bus/rail
  schedules from King County Metro & Sound Transit, including the 2 Line light
  rail to Redmond).
- **FastAPI** is the middle layer: makes the grid, hammers OTP with ~hundreds to
  thousands of parallel queries, caches answers in SQLite, returns GeoJSON.
- **React + MapLibre** is the map UI.

---

## 2. Two things to understand before you change anything

**Driving is free-flow.** OTP doesn't know about traffic jams — it routes cars at
speed-limit speed. Transit, on the other hand, uses real schedules and varies by
time of day. So at rush hour the comparison flatters driving. The UI has a
**congestion factor** slider that multiplies driving times to compensate. If you
ever want *real* traffic-aware driving, that's the one thing only a paid API
(Google/Azure) does — and the code has a clean seam (`backend/otp_client.py`) to
add one without rewriting anything.

**The color scale auto-fits each map.** The reddest color is pinned to the single
worst cell in *that* map, so two different maps aren't directly comparable by
color — read the legend numbers. (Easy to change to a fixed scale if you prefer.)

---

## 3. Codebase tour

```
otp/          The routing engine + its data + config (data is downloaded, not in git)
backend/
  grid.py       Redmond bounding box + how the grid is generated
  otp_client.py The exact GraphQL query sent to OTP (transit & car)
  cache.py      SQLite cache of travel times
  main.py       The /api/heatmap endpoint: ties it together, computes ratio/diff/stats
frontend/src/
  App.jsx       Map, all the controls, compute/clear logic
  colors.js     The color scales + legend math
  Legend.jsx    The legend
scripts/        fetch-data, build-graph, run-otp, run-backend, start-all
```

Data flows: **App.jsx** builds a request → **main.py** makes the grid + queries
→ **otp_client.py** talks to OTP → results cached in **cache.py** → GeoJSON back
to **App.jsx** → **colors.js** paints it.

---

## 4. Extending it with Claude Code

This repo is set up to be extended with [Claude Code](https://claude.com/claude-code).
There's a `CLAUDE.md` at the root that gives Claude the architecture, file map,
ports, and gotchas automatically.

**Getting started:**
1. Install Claude Code and open a terminal in this repo folder.
2. Run `claude`.
3. Ask for what you want in plain English. Because `CLAUDE.md` is loaded, Claude
   already knows the layout.

**Example prompts that work well here:**
- "Add a fixed-vs-auto toggle for the color scale legend."
- "Show the walking portion of each transit trip in the hover tooltip." (The data
  is already available from OTP — `otp_client.py` just needs to request `walkTime`,
  and `main.py` needs to pass it through.)
- "Add a bike mode alongside transit and driving."
- "Let me export the current heat map as a high-resolution PNG poster with a title
  and legend baked in."
- "Add a second origin so I can compare two commutes side by side."
- "Make the Redmond bounding box configurable from the UI." (Starts in `grid.py`
  `REDMOND_BBOX` and the `/api/config` endpoint.)

**Tips:** Point Claude at the relevant file when you can ("in `backend/main.py`…").
Ask it to run the backend/frontend and verify in the browser before you accept a
change. If something transit-related looks wrong, the first suspect is stale GTFS
data (see §6).

---

## 5. A backlog of ideas (roughly easy → hard)

| Idea | Where to start | Notes |
|------|----------------|-------|
| Show walk time in tooltip | `otp_client.py` (request `walkTime`), `main.py`, `App.jsx` | Data already in OTP |
| Fixed vs auto color scale toggle | `colors.js`, `App.jsx` | Good for comparing maps |
| Shareable URL (encode origin/time/settings) | `App.jsx` | Read/write `window.location` |
| Poster PNG/SVG export | `App.jsx` (map export) + a legend overlay | For printing |
| Bike & walk-only modes | `otp_client.py` mode sets, UI toggle | OTP supports both |
| Compare two origins | backend + `App.jsx` | Diff of two heat maps |
| Auto rush-hour congestion profile | `main.py` congestion logic | Time-of-day curve |
| Isochrone view (reachable-in-N-min bands) | OTP isochrone API | Different OTP endpoint |
| Real traffic-aware driving | `otp_client.py` seam | Requires a paid API key |
| Expand beyond Redmond | `grid.py` bbox; OTP graph already covers the metro | Just widen the box |

---

## 6. Keeping transit data fresh

GTFS feeds change (service changes ~quarterly). To refresh:

```powershell
scripts\fetch-data.ps1     # re-downloads the latest OSM + GTFS
scripts\build-graph.ps1    # rebuilds otp\graph.obj
# restart OTP
```

The OSM extract and GTFS feeds are pulled from Geofabrik, King County Metro, and
Sound Transit (URLs live in `scripts/fetch-data.*`).

---

## 7. Gotchas

- **OTP config uses relative paths** (`otp/build-config.json`). Don't hardcode
  absolute paths — it breaks on other machines.
- **OTP needs GTFS listed explicitly** in `build-config.json`; it won't auto-find
  transit zips (it does auto-find OSM).
- **Backend auto-reloads** on `.py` edits. **OTP does not** — rebuild + restart
  after changing its config or data.
- **Delete `backend/cache.db`** to force fresh routing (e.g. after a data refresh).
- **Python 3.14**: stick to pure-Python / wheel-available deps.

Have fun with it. — Steven
