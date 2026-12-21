"""Real GeoTIFF DEM loader and clip/resample utility for FloodTwin-IITR."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Tuple, overload, Literal

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.enums import Resampling
from rasterio.windows import from_bounds

WGS84 = CRS.from_epsg(4326)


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
        raise ValueError(f"No Polygon or LineString geometries found in {path}")
    return (float(min(lons)), float(min(lats)), float(max(lons)), float(max(lats)))


@overload
def load_real_dem(
    tif_path: str | Path = "data/iitr_dem.tif",
    geojson_path: str | Path = "data/iitr_zone.geojson",
    rows: int = 40,
    cols: int = 40,
    expected_crs: str = "EPSG:4326",
    return_nodata_mask: Literal[False] = False,
) -> Tuple[np.ndarray, Tuple[float, float, float, float]]: ...


@overload
def load_real_dem(
    tif_path: str | Path = "data/iitr_dem.tif",
    geojson_path: str | Path = "data/iitr_zone.geojson",
    rows: int = 40,
    cols: int = 40,
    expected_crs: str = "EPSG:4326",
    return_nodata_mask: Literal[True] = True,
) -> Tuple[np.ndarray, Tuple[float, float, float, float], np.ndarray]: ...


def load_real_dem(
    tif_path: str | Path = "data/iitr_dem.tif",
    geojson_path: str | Path = "data/iitr_zone.geojson",
    rows: int = 40,
    cols: int = 40,
    expected_crs: str = "EPSG:4326",
    return_nodata_mask: bool = False,
):
    """
    Read a real GeoTIFF DEM, validate its CRS, clip to the GeoJSON study zone,
    and resample to (rows, cols) while preserving NaN / NoData cells.

    Parameters
    ----------
    tif_path : str | Path
        Path to the input GeoTIFF DEM.
    geojson_path : str | Path
        Path to the Overpass GeoJSON study zone defining WGS84 bounds.
    rows, cols : int
        Target output grid shape.
    expected_crs : str, default "EPSG:4326"
        Expected CRS of the input GeoTIFF.
    return_nodata_mask : bool, default False
        If True, also return a boolean mask where True indicates NoData/missing coverage.
    """
    tif = Path(tif_path)
    if not tif.exists():
        raise FileNotFoundError(f"Real DEM GeoTIFF not found at: {tif.resolve()}")

    bounds = _geojson_latlon_bounds(geojson_path)
    min_lon, min_lat, max_lon, max_lat = bounds
    target_crs = CRS.from_user_input(expected_crs)

    with rasterio.open(tif) as src:
        if src.crs is None:
            raise ValueError(f"Input GeoTIFF {tif} is missing a CRS definition.")
        if src.crs != target_crs:
            raise ValueError(
                f"Input GeoTIFF CRS mismatch: expected {target_crs.to_string()}, "
                f"got {src.crs.to_string()}."
            )

        window = from_bounds(min_lon, min_lat, max_lon, max_lat, src.transform)
        data = src.read(
            1,
            window=window,
            out_shape=(rows, cols),
            resampling=Resampling.bilinear,
            boundless=True,
            fill_value=np.nan,
        ).astype(np.float64)
        valid_mask = src.read_masks(
            1,
            window=window,
            out_shape=(rows, cols),
            resampling=Resampling.nearest,
            boundless=True,
        )
        data = np.where(valid_mask == 0, np.nan, data)

    dem = np.flipud(data)
    nodata_mask = np.isnan(dem)

    if return_nodata_mask:
        return dem, bounds, nodata_mask
    return dem, bounds
