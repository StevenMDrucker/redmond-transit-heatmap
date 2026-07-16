"""Tiny SQLite cache for OTP durations, keyed by (origin, date, time, dest, mode).

A cached row with seconds=NULL means 'we asked OTP and it was unreachable' — so
we don't re-query hopeless cells. Absence of a row means 'not yet queried'.
"""
from __future__ import annotations
import os
import sqlite3

DB_PATH = os.environ.get("HEATMAP_DB", os.path.join(os.path.dirname(__file__), "cache.db"))


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(DB_PATH)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute(
        """CREATE TABLE IF NOT EXISTS durations (
            okey TEXT, date TEXT, time TEXT, lat REAL, lon REAL, mode TEXT,
            seconds INTEGER,
            PRIMARY KEY (okey, date, time, lat, lon, mode)
        )"""
    )
    return c


def origin_key(lat: float, lon: float) -> str:
    return f"{lat:.5f},{lon:.5f}"


def get_many(okey: str, date: str, time: str, keys: list[tuple[float, float, str]]) -> dict:
    """keys: list of (lat, lon, mode). Returns {(lat,lon,mode): seconds_or_None} for cached rows only."""
    out = {}
    c = _conn()
    try:
        cur = c.execute(
            "SELECT lat, lon, mode, seconds FROM durations WHERE okey=? AND date=? AND time=?",
            (okey, date, time),
        )
        wanted = set(keys)
        for lat, lon, mode, seconds in cur.fetchall():
            k = (lat, lon, mode)
            if k in wanted:
                out[k] = seconds
    finally:
        c.close()
    return out


def put_many(okey: str, date: str, time: str, rows: list[tuple[float, float, str, int | None]]) -> None:
    """rows: list of (lat, lon, mode, seconds_or_None)."""
    c = _conn()
    try:
        c.executemany(
            "INSERT OR REPLACE INTO durations (okey,date,time,lat,lon,mode,seconds) VALUES (?,?,?,?,?,?,?)",
            [(okey, date, time, lat, lon, mode, sec) for (lat, lon, mode, sec) in rows],
        )
        c.commit()
    finally:
        c.close()
