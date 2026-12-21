"""Exact budget-constrained drainage upgrade optimizer for FloodTwin-IITR."""

from __future__ import annotations

from itertools import combinations
from typing import Any, Dict, List

import numpy as np

from hydrology.d8_flow import AVAILABLE_UPGRADES, simulate_waterlogging


def optimize_drainage_upgrades(
    dem: np.ndarray,
    rainfall_mm_hr: float,
    max_budget_lakhs: float,
    flood_threshold_m: float = 0.08,
    cell_size_m: float = 25.0,
) -> Dict[str, Any]:
    """
    Find the exact subset of AVAILABLE_UPGRADES within max_budget_lakhs
    that minimizes flooded area (%) (ties broken by max_depth_m, then cost).
    """
    upgrade_keys = list(AVAILABLE_UPGRADES.keys())
    best: Dict[str, Any] | None = None

    for r in range(len(upgrade_keys) + 1):
        for combo in combinations(upgrade_keys, r):
            cost = sum(AVAILABLE_UPGRADES[k].cost_lakhs_inr for k in combo)
            if cost > max_budget_lakhs + 1e-9:
                continue

            sim = simulate_waterlogging(
                dem,
                rainfall_mm_hr=rainfall_mm_hr,
                selected_upgrades=list(combo),
                flood_threshold_m=flood_threshold_m,
                cell_size_m=cell_size_m,
            )
            score = (sim["flooded_pct"], sim["max_depth_m"], cost)
            if best is None or score < best["_score"]:
                best = {
                    "selected_keys": list(combo),
                    "selected_names": [AVAILABLE_UPGRADES[k].name for k in combo],
                    "cost_lakhs_inr": float(cost),
                    "flooded_pct": float(sim["flooded_pct"]),
                    "max_depth_m": float(sim["max_depth_m"]),
                    "effective_rainfall_mm_hr": float(sim["effective_rainfall_mm_hr"]),
                    "_score": score,
                }

    assert best is not None
    best.pop("_score", None)
    return best
