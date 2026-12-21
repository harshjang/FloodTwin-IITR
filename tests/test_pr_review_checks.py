"""Unit tests covering DEM CRS/NoData handling, OSM GeoJSON bounds, and the budget optimizer."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_bounds

from geospatial.dem_loader import _geojson_latlon_bounds, load_real_dem
from hydrology.d8_flow import AVAILABLE_UPGRADES
from hydrology.optimizer import optimize_drainage_upgrades


def _write_test_geotiff(path: Path, array: np.ndarray, crs: str | None, nodata: float | None = -9999.0) -> None:
    rows, cols = array.shape
    transform = from_bounds(77.88, 29.85, 77.91, 29.88, cols, rows)
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=rows,
        width=cols,
        count=1,
        dtype=array.dtype,
        crs=crs,
        transform=transform,
        nodata=nodata,
    ) as dst:
        dst.write(array, 1)


def _write_test_geojson(path: Path) -> None:
    fc = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"building": "yes"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[77.885, 29.858], [77.905, 29.858], [77.905, 29.872], [77.885, 29.872], [77.885, 29.858]]],
                },
            }
        ],
    }
    path.write_text(json.dumps(fc), encoding="utf-8")


def test_geojson_bounds_and_real_file():
    repo_geojson = Path("data/iitr_zone.geojson")
    if repo_geojson.exists():
        min_lon, min_lat, max_lon, max_lat = _geojson_latlon_bounds(repo_geojson)
        assert min_lon < max_lon
        assert min_lat < max_lat


def test_load_real_dem_preserves_nodata_mask(tmp_path: Path):
    gj = tmp_path / "zone.geojson"
    tif = tmp_path / "dem.tif"
    _write_test_geojson(gj)

    arr = np.full((10, 10), 260.0, dtype=np.float32)
    arr[4:6, 4:6] = -9999.0
    _write_test_geotiff(tif, arr, crs="EPSG:4326", nodata=-9999.0)

    dem, bounds, nodata_mask = load_real_dem(tif, gj, rows=10, cols=10, return_nodata_mask=True)
    assert dem.shape == (10, 10)
    assert nodata_mask.shape == (10, 10)
    assert nodata_mask.any(), "NoData cells must be preserved instead of median-filled"
    assert np.all(np.isnan(dem[nodata_mask]))
    assert bounds[0] < bounds[2] and bounds[1] < bounds[3]


def test_load_real_dem_rejects_missing_or_wrong_crs(tmp_path: Path):
    gj = tmp_path / "zone.geojson"
    _write_test_geojson(gj)
    arr = np.full((8, 8), 260.0, dtype=np.float32)

    tif_no_crs = tmp_path / "no_crs.tif"
    _write_test_geotiff(tif_no_crs, arr, crs=None)
    with pytest.raises(ValueError, match="missing a CRS"):
        load_real_dem(tif_no_crs, gj, rows=8, cols=8)

    tif_wrong_crs = tmp_path / "wrong_crs.tif"
    _write_test_geotiff(tif_wrong_crs, arr, crs="EPSG:32643")
    with pytest.raises(ValueError, match="CRS mismatch"):
        load_real_dem(tif_wrong_crs, gj, rows=8, cols=8)


def test_optimizer_respects_budget_and_finds_baseline():
    # Simple sloping bowl DEM
    x = np.linspace(-1, 1, 12)
    xx, yy = np.meshgrid(x, x)
    dem = 265.0 + 2.0 * (xx**2 + yy**2)

    zero_res = optimize_drainage_upgrades(dem, rainfall_mm_hr=90.0, max_budget_lakhs=0.0)
    assert zero_res["selected_keys"] == []
    assert zero_res["cost_lakhs_inr"] == 0.0

    cap = 25.0
    res = optimize_drainage_upgrades(dem, rainfall_mm_hr=90.0, max_budget_lakhs=cap)
    assert res["cost_lakhs_inr"] <= cap + 1e-9
    for key in res["selected_keys"]:
        assert key in AVAILABLE_UPGRADES
