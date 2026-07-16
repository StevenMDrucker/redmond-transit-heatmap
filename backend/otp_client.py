"""Async client for OpenTripPlanner 2.6 GTFS GraphQL API (/otp/gtfs/v1).

Returns trip duration in seconds for a given origin -> destination, mode set,
date and departure time. The `plan` query finds the best itinerary leaving at
or after the requested time, so transit durations include realistic wait time.
"""
from __future__ import annotations
import asyncio
import os
import httpx

OTP_GRAPHQL = os.environ.get("OTP_GRAPHQL", "http://localhost:8080/otp/gtfs/v1")

TRANSIT_MODES = "[{mode: WALK}, {mode: TRANSIT}]"
CAR_MODES = "[{mode: CAR}]"

_PLAN = """{
  plan(
    from: {lat: %.6f, lon: %.6f}
    to: {lat: %.6f, lon: %.6f}
    date: "%s"
    time: "%s"
    transportModes: %s
    numItineraries: 1
  ) {
    itineraries { duration }
  }
}"""


def build_query(from_lat, from_lon, to_lat, to_lon, date, time, modes) -> str:
    return _PLAN % (from_lat, from_lon, to_lat, to_lon, date, time, modes)


async def query_duration(client: httpx.AsyncClient, sem: asyncio.Semaphore,
                         from_lat, from_lon, to_lat, to_lon,
                         date: str, time: str, modes: str) -> int | None:
    """Return trip duration in seconds, or None if unreachable / error."""
    q = build_query(from_lat, from_lon, to_lat, to_lon, date, time, modes)
    async with sem:
        try:
            r = await client.post(OTP_GRAPHQL, json={"query": q}, timeout=40.0)
            r.raise_for_status()
            payload = r.json()
        except Exception:
            return None
    plan = (payload.get("data") or {}).get("plan") or {}
    its = plan.get("itineraries") or []
    if not its:
        return None
    return its[0].get("duration")


async def health(client: httpx.AsyncClient) -> bool:
    """True if OTP responds to a trivial GraphQL query."""
    try:
        r = await client.post(OTP_GRAPHQL, json={"query": "{ feeds { feedId } }"}, timeout=10.0)
        r.raise_for_status()
        return "data" in r.json()
    except Exception:
        return False
