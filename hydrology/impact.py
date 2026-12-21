"""Building and road flood-risk impact assessment for FloodTwin-IITR."""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pandas as pd


def _sample_depth(
    water_depth: np.ndarray,
    x: float,
    y: float,
    extent_x: float,
    extent_y: float,
) -> float:
    """Nearest-cell water depth lookup in meters for local metric coordinates."""
    rows, cols = water_depth.shape
    ix = int(np.clip(round((x / max(extent_x, 1e-6)) * (cols - 1)), 0, cols - 1))
    iy = int(np.clip(round((y / max(extent_y, 1e-6)) * (rows - 1)), 0, rows - 1))
    return float(water_depth[iy, ix])


def _classify_risk(max_depth_m: float, threshold_m: float) -> str:
    if max_depth_m < threshold_m:
        return "Safe"
    if max_depth_m < threshold_m + 0.12:
        return "Low"
    if max_depth_m < threshold_m + 0.25:
        return "Moderate"
    return "Severe"


def assess_osm_impact(
    osm_data: Dict,
    water_depth: np.ndarray,
    threshold_m: float,
) -> Tuple[pd.DataFrame, pd.DataFrame, List[str], List[bool]]:
    """
    Compute building and road flood-risk metrics from OSM footprints and water depth grid.

    Returns:
      - buildings_df: DataFrame of building impact records sorted by severity/depth
      - roads_df: DataFrame of road impact records
      - building_risks: list of risk labels aligned with osm_data["buildings"]
      - road_submerged: list of bools aligned with osm_data["roads"]
    """
    x_min, x_max, y_min, y_max = osm_data["bounds"]
    extent_x = max(x_max - x_min, 1.0)
    extent_y = max(y_max - y_min, 1.0)

    bldg_rows = []
    building_risks: List[str] = []

    for bldg in osm_data["buildings"]:
        xs = bldg["x"] - x_min
        ys = bldg["y"] - y_min
        cx, cy = float(np.mean(xs)), float(np.mean(ys))

        depths = [
            _sample_depth(water_depth, float(x), float(y), extent_x, extent_y)
            for x, y in zip(xs, ys)
        ]
        depths.append(_sample_depth(water_depth, cx, cy, extent_x, extent_y))

        max_d = max(depths) if depths else 0.0
        mean_d = float(np.mean(depths)) if depths else 0.0
        risk = _classify_risk(max_d, threshold_m)
        building_risks.append(risk)

        bldg_rows.append(
            {
                "Building": bldg["name"],
                "Risk Level": risk,
                "Max Depth (m)": round(max_d, 3),
                "Avg Depth (m)": round(mean_d, 3),
                "Est. Height (m)": round(float(bldg["height"]), 1),
            }
        )

    road_rows = []
    road_submerged: List[bool] = []

    for road in osm_data["roads"]:
        xs = road["x"] - x_min
        ys = road["y"] - y_min
        depths = [
            _sample_depth(water_depth, float(x), float(y), extent_x, extent_y)
            for x, y in zip(xs, ys)
        ]
        max_d = max(depths) if depths else 0.0
        submerged = max_d >= threshold_m
        road_submerged.append(submerged)

        road_rows.append(
            {
                "Road Name": road["name"] if road["name"] else f"Unnamed ({road['highway']})",
                "Type": road["highway"],
                "Status": "Submerged" if submerged else "Below Threshold",
                "Max Depth (m)": round(max_d, 3),
            }
        )

    risk_order = {"Severe": 0, "Moderate": 1, "Low": 2, "Safe": 3}
    buildings_df = pd.DataFrame(bldg_rows)
    if not buildings_df.empty:
        buildings_df["_ord"] = buildings_df["Risk Level"].map(risk_order)
        buildings_df = (
            buildings_df.sort_values(by=["_ord", "Max Depth (m)"], ascending=[True, False])
            .drop(columns=["_ord"])
            .reset_index(drop=True)
        )

    roads_df = pd.DataFrame(road_rows)
    if not roads_df.empty:
        roads_df = roads_df.sort_values(
            by=["Status", "Max Depth (m)"], ascending=[False, False]
        ).reset_index(drop=True)

    return buildings_df, roads_df, building_risks, road_submerged
