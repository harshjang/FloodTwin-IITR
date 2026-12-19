"""Synthetic DEM generation and terrain preprocessing for FloodTwin-IITR.

Note: CRS is explicitly treated as provisional (EPSG:32643, UTM Zone 43N)
and boundary-checked per PR #13 guidance until an official study boundary
is approved.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


PROVISIONAL_CRS = "EPSG:32643"


@dataclass(frozen=True)
class TerrainGrid:
    """Container for a synthetic elevation grid and its provisional metadata."""

    dem: np.ndarray
    cell_size_m: float = 2.0
    crs: str = PROVISIONAL_CRS
    crs_status: str = "provisional_pending_boundary_check"
    data_source: str = "synthetic"
    nodata: float = -9999.0


def generate_synthetic_campus_dem(
    rows: int = 40,
    cols: int = 40,
    cell_size_m: float = 2.0,
    seed: int = 42,
) -> TerrainGrid:
    """Generate a synthetic IITR-like campus zone with a low-lying road corridor
    and a local depression (bowl) where monsoon waterlogging accumulates.
    """
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:rows, 0:cols]

    # Gentle natural slope from top-left (high) toward bottom-right (low)
    base_elevation = 268.0 - 0.04 * x - 0.03 * y

    # Low-lying road corridor running roughly horizontally across the zone
    road_center = rows * 0.52
    road_trough = -0.35 * np.exp(-((y - road_center) ** 2) / (2 * 2.5**2))

    # Local depression / waterlogging hotspot
    bowl_y, bowl_x = rows * 0.55, cols * 0.58
    depression = -0.55 * np.exp(
        -((y - bowl_y) ** 2 + (x - bowl_x) ** 2) / (2 * 4.5**2)
    )

    # Subtle micro-topography noise
    noise = rng.normal(0.0, 0.03, size=(rows, cols))

    dem = (base_elevation + road_trough + depression + noise).astype(np.float64)
    return TerrainGrid(dem=dem, cell_size_m=cell_size_m)


def compute_slope_percent(dem: np.ndarray, cell_size_m: float = 2.0) -> np.ndarray:
    """Compute terrain slope in percent rise/run using central differences."""
    dy, dx = np.gradient(dem, cell_size_m)
    return np.hypot(dx, dy) * 100.0
