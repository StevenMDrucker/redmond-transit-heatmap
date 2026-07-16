"""Grid generation over a bounding box, in meters, producing cell centroids + polygons."""
from __future__ import annotations
import math
from dataclasses import dataclass

# Redmond, WA bounding box (destinations for the heat map).
REDMOND_BBOX = {
    "min_lat": 47.620,
    "max_lat": 47.730,
    "min_lon": -122.170,
    "max_lon": -122.050,
}

M_PER_DEG_LAT = 111_320.0


def m_per_deg_lon(lat_deg: float) -> float:
    return 111_320.0 * math.cos(math.radians(lat_deg))


@dataclass
class Cell:
    idx: int
    lat: float          # centroid
    lon: float          # centroid
    min_lat: float
    max_lat: float
    min_lon: float
    max_lon: float

    def polygon(self) -> list[list[float]]:
        """GeoJSON ring [lon, lat], closed."""
        return [
            [self.min_lon, self.min_lat],
            [self.max_lon, self.min_lat],
            [self.max_lon, self.max_lat],
            [self.min_lon, self.max_lat],
            [self.min_lon, self.min_lat],
        ]


def build_grid(bbox: dict | None = None, cell_meters: float = 500.0) -> list[Cell]:
    """Tile bbox into square-ish cells of ~cell_meters on a side."""
    b = bbox or REDMOND_BBOX
    center_lat = (b["min_lat"] + b["max_lat"]) / 2.0
    dlat = cell_meters / M_PER_DEG_LAT
    dlon = cell_meters / m_per_deg_lon(center_lat)

    n_lat = max(1, int(math.ceil((b["max_lat"] - b["min_lat"]) / dlat)))
    n_lon = max(1, int(math.ceil((b["max_lon"] - b["min_lon"]) / dlon)))

    cells: list[Cell] = []
    idx = 0
    for i in range(n_lat):
        row_min_lat = b["min_lat"] + i * dlat
        row_max_lat = min(b["max_lat"], row_min_lat + dlat)
        for j in range(n_lon):
            col_min_lon = b["min_lon"] + j * dlon
            col_max_lon = min(b["max_lon"], col_min_lon + dlon)
            cells.append(Cell(
                idx=idx,
                lat=(row_min_lat + row_max_lat) / 2.0,
                lon=(col_min_lon + col_max_lon) / 2.0,
                min_lat=row_min_lat, max_lat=row_max_lat,
                min_lon=col_min_lon, max_lon=col_max_lon,
            ))
            idx += 1
    return cells
