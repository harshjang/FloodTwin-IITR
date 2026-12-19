"""Deterministic unit tests for geospatial terrain and D8 hydrology modules."""

import numpy as np

from geospatial.terrain import PROVISIONAL_CRS, generate_synthetic_campus_dem
from hydrology.d8_flow import (
    NODATA_FLOW,
    compute_d8_flow_direction,
    compute_flow_accumulation,
    simulate_waterlogging,
)


def test_provisional_crs_metadata():
    grid = generate_synthetic_campus_dem(rows=10, cols=10)
    assert grid.crs == PROVISIONAL_CRS
    assert grid.crs_status == "provisional_pending_boundary_check"
    assert grid.data_source == "synthetic"
    assert grid.dem.shape == (10, 10)


def test_d8_east_slope_accumulation():
    """Uniform slope decreasing eastward: each row accumulates 1, 2, 3."""
    dem = np.array(
        [
            [3.0, 2.0, 1.0],
            [3.0, 2.0, 1.0],
            [3.0, 2.0, 1.0],
        ],
        dtype=np.float64,
    )
    fdir = compute_d8_flow_direction(dem, cell_size_m=1.0)
    acc = compute_flow_accumulation(fdir)

    assert np.all(fdir[:, :2] == 1)  # East
    assert np.all(fdir[:, 2] == 0)   # Edge / outlet
    expected_acc = np.array(
        [
            [1, 2, 3],
            [1, 2, 3],
            [1, 2, 3],
        ],
        dtype=np.int32,
    )
    np.testing.assert_array_equal(acc, expected_acc)


def test_d8_nodata_handling():
    """NoData cells are marked -1 in flow direction and 0 in accumulation."""
    dem = np.array(
        [
            [5.0, 4.0, -9999.0],
            [4.0, 3.0, 2.0],
        ],
        dtype=np.float64,
    )
    fdir = compute_d8_flow_direction(dem, cell_size_m=1.0, nodata=-9999.0)
    acc = compute_flow_accumulation(fdir)

    assert fdir[0, 2] == NODATA_FLOW
    assert acc[0, 2] == 0


def test_drainage_upgrades_reduce_waterlogging():
    """Adding drainage upgrades must reduce flooded area and max water depth."""
    grid = generate_synthetic_campus_dem(rows=30, cols=30, seed=42)
    baseline = simulate_waterlogging(grid.dem, rainfall_mm_hr=90.0, selected_upgrades=[])
    upgraded = simulate_waterlogging(
        grid.dem,
        rainfall_mm_hr=90.0,
        selected_upgrades=["storm_drains", "permeable_pavement"],
    )

    assert upgraded["flooded_pct"] <= baseline["flooded_pct"]
    assert upgraded["max_depth_m"] <= baseline["max_depth_m"]
    assert upgraded["budget_lakhs_inr"] == 30.0
