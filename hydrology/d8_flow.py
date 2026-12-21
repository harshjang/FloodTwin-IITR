"""Deterministic D8 flow routing and synthetic waterlogging simulation.

Conventions:
- 8-neighbor D8 direction codes follow standard ESRI powers of 2:
    E=1, SE=2, S=4, SW=8, W=16, NW=32, N=64, NE=128
- 0 denotes a sink, flat cell (no strictly lower neighbor), or grid edge
  with no valid downhill neighbor.
- -1 denotes a NoData cell.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


# (dr, dc, code, distance_multiplier)
D8_NEIGHBORS: tuple[tuple[int, int, int, float], ...] = (
    (0, 1, 1, 1.0),
    (1, 1, 2, np.sqrt(2.0)),
    (1, 0, 4, 1.0),
    (1, -1, 8, np.sqrt(2.0)),
    (0, -1, 16, 1.0),
    (-1, -1, 32, np.sqrt(2.0)),
    (-1, 0, 64, 1.0),
    (-1, 1, 128, np.sqrt(2.0)),
)

CODE_TO_OFFSET: dict[int, tuple[int, int]] = {
    code: (dr, dc) for dr, dc, code, _ in D8_NEIGHBORS
}

NODATA_FLOW = -1


@dataclass(frozen=True)
class DrainageUpgrade:
    """Simulated drainage intervention with cost and retention capacity."""

    name: str
    cost_lakhs_inr: float
    depth_reduction_m: float
    infiltration_bonus_mm_hr: float


AVAILABLE_UPGRADES: dict[str, DrainageUpgrade] = {
    "storm_drains": DrainageUpgrade(
        name="Extra Storm Drains",
        cost_lakhs_inr=12.0,
        depth_reduction_m=0.14,
        infiltration_bonus_mm_hr=18.0,
    ),
    "permeable_pavement": DrainageUpgrade(
        name="Permeable Pavement",
        cost_lakhs_inr=18.0,
        depth_reduction_m=0.10,
        infiltration_bonus_mm_hr=25.0,
    ),
    "retention_trench": DrainageUpgrade(
        name="Bioswale / Retention Trench",
        cost_lakhs_inr=9.0,
        depth_reduction_m=0.09,
        infiltration_bonus_mm_hr=12.0,
    ),
}


def compute_d8_flow_direction(
    dem: np.ndarray,
    cell_size_m: float = 2.0,
    nodata: float | None = -9999.0,
) -> np.ndarray:
    """Compute D8 steepest-descent flow direction matrix."""
    rows, cols = dem.shape
    fdir = np.zeros((rows, cols), dtype=np.int32)

    for r in range(rows):
        for c in range(cols):
            z0 = dem[r, c]
            if nodata is not None and (np.isnan(z0) or z0 == nodata):
                fdir[r, c] = NODATA_FLOW
                continue

            best_slope = 0.0
            best_code = 0

            for dr, dc, code, dist_mult in D8_NEIGHBORS:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < rows and 0 <= nc < cols):
                    continue
                zn = dem[nr, nc]
                if nodata is not None and (np.isnan(zn) or zn == nodata):
                    continue
                slope = (z0 - zn) / (cell_size_m * dist_mult)
                if slope > best_slope:
                    best_slope = slope
                    best_code = code

            fdir[r, c] = best_code

    return fdir


def compute_flow_accumulation(fdir: np.ndarray) -> np.ndarray:
    """Compute upstream contributing cell count for each valid cell.

    Boundary/NoData convention:
    - Each valid cell starts with accumulation = 1 (counts itself).
    - NoData cells (fdir == -1) receive accumulation = 0.
    - Cells follow their D8 pointer downhill; cycles are safely ignored.
    """
    rows, cols = fdir.shape
    acc = np.where(fdir == NODATA_FLOW, 0, 1).astype(np.int32)
    indegree = np.zeros((rows, cols), dtype=np.int32)

    for r in range(rows):
        for c in range(cols):
            code = int(fdir[r, c])
            if code in CODE_TO_OFFSET:
                dr, dc = CODE_TO_OFFSET[code]
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and fdir[nr, nc] != NODATA_FLOW:
                    indegree[nr, nc] += 1

    queue = [
        (r, c)
        for r in range(rows)
        for c in range(cols)
        if fdir[r, c] != NODATA_FLOW and indegree[r, c] == 0
    ]

    while queue:
        r, c = queue.pop()
        code = int(fdir[r, c])
        if code not in CODE_TO_OFFSET:
            continue
        dr, dc = CODE_TO_OFFSET[code]
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols and fdir[nr, nc] != NODATA_FLOW:
            acc[nr, nc] += acc[r, c]
            indegree[nr, nc] -= 1
            if indegree[nr, nc] == 0:
                queue.append((nr, nc))

    return acc


def simulate_waterlogging(
    dem: np.ndarray,
    rainfall_mm_hr: float,
    selected_upgrades: list[str] | None = None,
    flood_threshold_m: float = 0.08,
    cell_size_m: float = 2.0,
) -> dict[str, object]:
    """Simulate synthetic water depth and flooded-area metrics."""
    selected = selected_upgrades or []
    total_cost = 0.0
    depth_reduction = 0.0
    infiltration_bonus = 0.0

    for key in selected:
        upgrade = AVAILABLE_UPGRADES.get(key)
        if upgrade:
            total_cost += upgrade.cost_lakhs_inr
            depth_reduction += upgrade.depth_reduction_m
            infiltration_bonus += upgrade.infiltration_bonus_mm_hr

    fdir = compute_d8_flow_direction(dem, cell_size_m=cell_size_m)
    acc = compute_flow_accumulation(fdir)

    # Effective runoff after base soil infiltration + drainage upgrades
    base_infiltration_mm_hr = 15.0
    effective_rainfall = max(0.0, rainfall_mm_hr - base_infiltration_mm_hr - infiltration_bonus)

    # Normalize elevation relative to local mean to emphasize low-lying pockets
    rel_depth_bias = np.clip((np.median(dem) - dem), 0.0, None)
    norm_acc = np.log1p(acc) / max(np.log1p(acc.max()), 1e-6)

    raw_water_depth = (effective_rainfall / 120.0) * (0.65 * rel_depth_bias + 0.35 * norm_acc)
    water_depth = np.clip(raw_water_depth - depth_reduction, 0.0, None)

    flooded_mask = water_depth >= flood_threshold_m
    flooded_pct = float(flooded_mask.mean() * 100.0)

    return {
        "flow_direction": fdir,
        "flow_accumulation": acc,
        "water_depth_m": water_depth,
        "flooded_mask": flooded_mask,
        "flooded_pct": flooded_pct,
        "max_depth_m": float(water_depth.max()),
        "budget_lakhs_inr": total_cost,
        "effective_rainfall_mm_hr": effective_rainfall,
    }
