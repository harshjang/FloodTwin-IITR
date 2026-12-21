import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

# Approximate meters per degree at IIT Roorkee latitude (~29.86° N)
_LAT0_DEFAULT = 29.8649
_LON0_DEFAULT = 77.8965


def _latlon_to_xy(
    lon: float, lat: float, lon0: float, lat0: float
) -> Tuple[float, float]:
    """Convert WGS84 lon/lat to local tangent-plane meters (x=East, y=North)."""
    x = (lon - lon0) * 111_320.0 * math.cos(math.radians(lat0))
    y = (lat - lat0) * 110_540.0
    return x, y


def load_osm_geojson(
    geojson_path: str | Path = "data/iitr_zone.geojson",
) -> Dict:
    """
    Load buildings and roads from an Overpass Turbo GeoJSON export
    and project them into a local metric coordinate system (meters).

    Returns a dict with:
      - buildings: list of {"name": str, "x": np.ndarray, "y": np.ndarray, "height": float}
      - roads: list of {"name": str, "highway": str, "x": np.ndarray, "y": np.ndarray}
      - bounds: (x_min, x_max, y_min, y_max)
      - origin: (lon0, lat0)
    """
    path = Path(geojson_path)
    if not path.exists():
        raise FileNotFoundError(f"GeoJSON file not found at: {path.resolve()}")

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    features = data.get("features", [])
    lons, lats = [], []

    for feat in features:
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

    lon0 = float(np.min(lons)) if lons else _LON0_DEFAULT
    lat0 = float(np.min(lats)) if lats else _LAT0_DEFAULT

    buildings: List[Dict] = []
    roads: List[Dict] = []
    all_x, all_y = [], []

    for feat in features:
        props = feat.get("properties") or {}
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates")
        if not coords:
            continue

        if "building" in props and gtype == "Polygon":
            ring = coords[0]
            xs, ys = zip(*[_latlon_to_xy(lon, lat, lon0, lat0) for lon, lat in ring])
            xs_arr, ys_arr = np.array(xs), np.array(ys)

            raw_h = props.get("height")
            raw_lvl = props.get("building:levels")
            if raw_h:
                try:
                    height = float(str(raw_h).replace("m", "").strip())
                except ValueError:
                    height = 10.0
            elif raw_lvl:
                try:
                    height = float(raw_lvl) * 3.5
                except ValueError:
                    height = 10.0
            else:
                height = 10.0

            buildings.append(
                {
                    "name": props.get("name", "Campus Building"),
                    "x": xs_arr,
                    "y": ys_arr,
                    "height": height,
                }
            )
            all_x.extend(xs)
            all_y.extend(ys)

        elif "highway" in props and gtype == "LineString":
            xs, ys = zip(*[_latlon_to_xy(lon, lat, lon0, lat0) for lon, lat in coords])
            xs_arr, ys_arr = np.array(xs), np.array(ys)
            roads.append(
                {
                    "name": props.get("name", ""),
                    "highway": props.get("highway", "road"),
                    "x": xs_arr,
                    "y": ys_arr,
                }
            )
            all_x.extend(xs)
            all_y.extend(ys)

    bounds = (
        (float(min(all_x)), float(max(all_x)), float(min(all_y)), float(max(all_y)))
        if all_x
        else (0.0, 500.0, 0.0, 500.0)
    )

    return {
        "buildings": buildings,
        "roads": roads,
        "bounds": bounds,
        "origin": (lon0, lat0),
    }
