"""Redmond transit-vs-driving heat map API.

POST /api/heatmap with an origin, date, departure time, grid resolution and a
driving congestion factor. For every grid cell over Redmond it asks OTP for a
transit duration and a driving duration from the origin, then returns GeoJSON
with per-cell transit/drive minutes, their ratio and their difference.

Note: self-hosted OTP routes driving at FREE-FLOW speed (no live traffic). The
congestion_factor multiplies driving time so rush-hour comparisons are honest.
"""
from __future__ import annotations
import asyncio
import statistics
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import cache
import otp_client as otp
from grid import REDMOND_BBOX, build_grid

CONCURRENCY = 24


class Origin(BaseModel):
    lat: float
    lon: float


class HeatmapRequest(BaseModel):
    origin: Origin
    date: str                                    # "YYYY-MM-DD"
    time: str                                    # "HH:MM" (local, 24h)
    cell_meters: float = Field(500, ge=50, le=2000)
    congestion_factor: float = Field(1.0, ge=1.0, le=3.0)


@asynccontextmanager
async def lifespan(app: FastAPI):
    limits = httpx.Limits(max_connections=CONCURRENCY + 8, max_keepalive_connections=CONCURRENCY)
    app.state.client = httpx.AsyncClient(limits=limits)
    yield
    await app.state.client.aclose()


app = FastAPI(title="Redmond Transit Heatmap", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


@app.get("/api/config")
async def get_config():
    return {
        "bbox": REDMOND_BBOX,
        "center": {
            "lat": (REDMOND_BBOX["min_lat"] + REDMOND_BBOX["max_lat"]) / 2,
            "lon": (REDMOND_BBOX["min_lon"] + REDMOND_BBOX["max_lon"]) / 2,
        },
        "defaults": {"cell_meters": 500, "congestion_factor": 1.0, "time": "08:00"},
    }


@app.get("/api/health")
async def get_health():
    ok = await otp.health(app.state.client)
    return {"otp": ok}


@app.post("/api/heatmap")
async def heatmap(req: HeatmapRequest):
    cells = build_grid(REDMOND_BBOX, req.cell_meters)
    okey = cache.origin_key(req.origin.lat, req.origin.lon)
    otp_time = req.time if len(req.time) > 5 else req.time + ":00"

    # Which (cell, mode) pairs do we need? Check cache first.
    wanted_keys = []
    for c in cells:
        wanted_keys.append((c.lat, c.lon, "transit"))
        wanted_keys.append((c.lat, c.lon, "car"))
    cached = cache.get_many(okey, req.date, req.time, wanted_keys)

    sem = asyncio.Semaphore(CONCURRENCY)
    client = app.state.client
    tasks = []          # (cell_lat, cell_lon, mode, coro)
    for c in cells:
        for mode, modes in (("transit", otp.TRANSIT_MODES), ("car", otp.CAR_MODES)):
            if (c.lat, c.lon, mode) in cached:
                continue
            tasks.append((
                c.lat, c.lon, mode,
                otp.query_duration(client, sem, req.origin.lat, req.origin.lon,
                                   c.lat, c.lon, req.date, otp_time, modes),
            ))

    results = await asyncio.gather(*(t[3] for t in tasks)) if tasks else []
    new_rows = []
    for (lat, lon, mode, _), seconds in zip(tasks, results):
        cached[(lat, lon, mode)] = seconds
        new_rows.append((lat, lon, mode, seconds))
    if new_rows:
        cache.put_many(okey, req.date, req.time, new_rows)

    # Build GeoJSON + collect stats.
    features = []
    ratios, diffs = [], []
    for c in cells:
        transit_s = cached.get((c.lat, c.lon, "transit"))
        drive_s = cached.get((c.lat, c.lon, "car"))
        drive_adj = round(drive_s * req.congestion_factor) if drive_s else None

        ratio = diff_min = None
        status = "ok"
        if transit_s is None and drive_s is None:
            status = "no_route"
        elif transit_s is None:
            status = "no_transit"
        elif drive_adj and drive_adj > 0:
            ratio = round(transit_s / drive_adj, 3)
            diff_min = round((transit_s - drive_adj) / 60, 1)
            ratios.append(ratio)
            diffs.append(diff_min)

        features.append({
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [c.polygon()]},
            "properties": {
                "idx": c.idx,
                "transit_min": round(transit_s / 60, 1) if transit_s else None,
                "drive_min": round(drive_adj / 60, 1) if drive_adj else None,
                "drive_free_min": round(drive_s / 60, 1) if drive_s else None,
                "ratio": ratio,
                "diff_min": diff_min,
                "status": status,
            },
        })

    def pct(vals, p):
        if not vals:
            return None
        vals = sorted(vals)
        k = max(0, min(len(vals) - 1, int(round((p / 100) * (len(vals) - 1)))))
        return vals[k]

    stats = {
        "cells": len(cells),
        "with_data": len(ratios),
        "ratio": {"p5": pct(ratios, 5), "p50": pct(ratios, 50), "p95": pct(ratios, 95),
                   "min": min(ratios) if ratios else None, "max": max(ratios) if ratios else None},
        "diff_min": {"p5": pct(diffs, 5), "p50": pct(diffs, 50), "p95": pct(diffs, 95),
                      "min": min(diffs) if diffs else None, "max": max(diffs) if diffs else None},
    }

    return {
        "type": "FeatureCollection",
        "features": features,
        "meta": {
            "origin": req.origin.model_dump(),
            "date": req.date, "time": req.time,
            "cell_meters": req.cell_meters,
            "congestion_factor": req.congestion_factor,
            "stats": stats,
        },
    }
