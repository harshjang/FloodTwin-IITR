"""Real GeoTIFF DEM loader and clip/resample utility for FloodTwin-IITR."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Tuple

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.windows import from_bounds


def _geojson_latlon_bounds(geojson_path: str | Path) -> Tuple[float, float, float, float]:
    """Return (min_lon, min_lat, max_lon, max_lat) from an Overpass GeoJSON file."""
    path = Path(geojson_path)
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    lons, lats = [], []
    for feat in data.get("features", []):
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates")
        if not coords:
            continue
        if gtype == "Polygon":
            for lon, lat in coords[0]:
                lons.append(lon)
                lats.append(lat)
        elif gtype == "LineString":
            for lon, lat in coords:
                lons.append(lon)
                lats.append(lat)

    if not lons:
        return (77.885, 29.858, 77.908, 29.875)
    return (float(min(lons)), float(min(lats)), float(max(lons)), float(max(lats)))


def load_real_dem(
    tif_path: str | Path = "data/iitr_dem.tif",
    geojson_path: str | Path = "data/iitr_zone.geojson",
    rows: int = 40,
    cols: int = 40,
) -> Tuple[np.ndarray, Tuple[float, float, float, float]]:
    """
    Read a real GeoTIFF DEM (WGS84 / EPSG:4326), clip to the GeoJSON study zone,
    and resample to (rows, cols) for fast D8 hydrology simulation.
    """
    tif = Path(tif_path)
    if not tif.exists():
        raise FileNotFoundError(f"Real DEM GeoTIFF not found at: {tif.resolve()}")

    bounds = _geojson_latlon_bounds(geojson_path)
    min_lon, min_lat, max_lon, max_lat = bounds

    with rasterio.open(tif) as src:
        window = from_bounds(min_lon, min_lat, max_lon, max_lat, src.transform)
        data = src.read(
            1,
            window=window,
            out_shape=(rows, cols),
            resampling=Resampling.bilinear,
            boundless=True,
            fill_value=np.nan,
        ).astype(np.float64)

        if src.nodata is not None:
            data = np.where(np.isclose(data, src.nodata), np.nan, data)

    if np.isnan(data).any():
        med = float(np.nanmedian(data)) if not np.all(np.isnan(data)) else 268.0
        data = np.where(np.isnan(data), med, data)

    dem = np.flipud(data)
    return dem, bounds
