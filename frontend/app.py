"""Interactive 3D FloodTwin-IITR Dashboard (Phase 1: Synthetic Data)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# Ensure repo root is on sys.path when launched via `streamlit run frontend/app.py`
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from geospatial.terrain import PROVISIONAL_CRS, compute_slope_percent, generate_synthetic_campus_dem
from hydrology.d8_flow import AVAILABLE_UPGRADES, simulate_waterlogging


def add_extruded_building(
    fig: go.Figure,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    base_z: float,
    height: float,
    color: str,
    name: str,
) -> None:
    """Add a simple extruded 3D building block (Mesh3d) onto the terrain."""
    top_z = base_z + height
    xs = [x0, x1, x1, x0, x0, x1, x1, x0]
    ys = [y0, y0, y1, y1, y0, y0, y1, y1]
    zs = [base_z, base_z, base_z, base_z, top_z, top_z, top_z, top_z]

    # Triangles covering bottom, top, and 4 side walls
    i = [0, 0, 4, 4, 0, 0, 1, 1, 2, 2, 3, 3]
    j = [1, 2, 5, 6, 1, 5, 2, 6, 3, 7, 0, 4]
    k = [2, 3, 6, 7, 5, 4, 6, 5, 7, 6, 4, 7]

    fig.add_trace(
        go.Mesh3d(
            x=xs,
            y=ys,
            z=zs,
            i=i,
            j=j,
            k=k,
            color=color,
            opacity=0.95,
            name=name,
            hoverinfo="name",
            showlegend=False,
        )
    )


st.set_page_config(
    page_title="FloodTwin-IITR | 3D Campus Flood Digital Twin",
    page_icon="🌊",
    layout="wide",
)

st.title("🌊 FloodTwin-IITR — 3D Campus Flood Digital Twin")
st.caption(
    f"**Phase 1 (Synthetic-Only)** · Provisional CRS: `{PROVISIONAL_CRS}` "
    "(pending official study-boundary check per PR #13)"
)

# Sidebar controls
st.sidebar.header("Simulation Controls")

rainfall_mm_hr = st.sidebar.slider(
    "Rainfall Intensity (mm/hr)",
    min_value=10,
    max_value=180,
    value=95,
    step=5,
    help="Adjust from light shower (10 mm/hr) to heavy monsoon cloudburst (180 mm/hr).",
)

flood_threshold_m = st.sidebar.slider(
    "Waterlogging Threshold (m)",
    min_value=0.02,
    max_value=0.30,
    value=0.08,
    step=0.02,
)

show_buildings = st.sidebar.checkbox("Show 3D Campus Buildings", value=True)
grid_size = st.sidebar.selectbox("Synthetic Grid Size", options=[30, 40, 50], index=1)
seed = st.sidebar.number_input("Terrain Seed", min_value=1, max_value=999, value=42, step=1)

st.sidebar.divider()
st.sidebar.subheader("Drainage Upgrades")
selected_upgrades: list[str] = []
for key, upgrade in AVAILABLE_UPGRADES.items():
    if st.sidebar.checkbox(
        f"{upgrade.name} (₹{upgrade.cost_lakhs_inr:.0f}L)",
        value=(key == "storm_drains"),
        help=(
            f"Depth reduction: {upgrade.depth_reduction_m:.2f} m · "
            f"Infiltration bonus: +{upgrade.infiltration_bonus_mm_hr:.0f} mm/hr"
        ),
    ):
        selected_upgrades.append(key)

# Generate terrain & run baseline vs upgraded simulations
grid = generate_synthetic_campus_dem(rows=grid_size, cols=grid_size, seed=int(seed))
dem = grid.dem
slope_pct = compute_slope_percent(dem, cell_size_m=grid.cell_size_m)

baseline = simulate_waterlogging(
    dem,
    rainfall_mm_hr=float(rainfall_mm_hr),
    selected_upgrades=[],
    flood_threshold_m=float(flood_threshold_m),
    cell_size_m=grid.cell_size_m,
)
upgraded = simulate_waterlogging(
    dem,
    rainfall_mm_hr=float(rainfall_mm_hr),
    selected_upgrades=selected_upgrades,
    flood_threshold_m=float(flood_threshold_m),
    cell_size_m=grid.cell_size_m,
)

# KPI row
col1, col2, col3, col4 = st.columns(4)
flood_delta = upgraded["flooded_pct"] - baseline["flooded_pct"]
depth_delta = upgraded["max_depth_m"] - baseline["max_depth_m"]

col1.metric(
    "Flooded Area (%)",
    f"{upgraded['flooded_pct']:.1f}%",
    delta=f"{flood_delta:+.1f}% vs baseline",
    delta_color="inverse",
)
col2.metric(
    "Max Water Depth (m)",
    f"{upgraded['max_depth_m']:.2f} m",
    delta=f"{depth_delta:+.2f} m vs baseline",
    delta_color="inverse",
)
col3.metric("Budget Used", f"₹{upgraded['budget_lakhs_inr']:.0f} Lakhs")
col4.metric("Effective Runoff", f"{upgraded['effective_rainfall_mm_hr']:.0f} mm/hr")

# Main 3D & comparison tabs
tab_3d, tab_compare, tab_hydro = st.tabs(
    ["3D Digital Twin", "Before vs. After", "Hydrology & Slope Layers"]
)

with tab_3d:
    x_m = np.arange(grid_size) * grid.cell_size_m
    y_m = np.arange(grid_size) * grid.cell_size_m
    extent_m = (grid_size - 1) * grid.cell_size_m

    # Synthetic land-cover surface color index: 0 = lawn/green, 1 = road corridor, 2 = plaza/paved
    land_cover = np.zeros((grid_size, grid_size), dtype=np.float64)
    y_idx, x_idx = np.mgrid[0:grid_size, 0:grid_size]
    road_center = grid_size * 0.52
    road_mask = np.abs(y_idx - road_center) <= max(1.5, grid_size * 0.05)
    land_cover[road_mask] = 1.0

    # Vertical cross-walk / connector path
    path_mask = (np.abs(x_idx - grid_size * 0.38) <= 1.2) & (y_idx > road_center)
    land_cover[path_mask] = 1.0

    fig_3d = go.Figure()
    fig_3d.add_trace(
        go.Surface(
            x=x_m,
            y=y_m,
            z=dem,
            surfacecolor=land_cover,
            colorscale=[
                [0.0, "#4f7d4a"],   # Lawn / campus green
                [0.49, "#6a9955"],
                [0.5, "#474c54"],   # Asphalt road corridor
                [1.0, "#5c636e"],
            ],
            cmin=0.0,
            cmax=1.0,
            name="Campus Terrain (Lawns & Roads)",
            showscale=False,
        )
    )

    # Blue -> Red waterlogging surface colored by water depth
    water_depth = upgraded["water_depth_m"]
    water_surface = np.where(water_depth >= flood_threshold_m, dem + water_depth, np.nan)
    fig_3d.add_trace(
        go.Surface(
            x=x_m,
            y=y_m,
            z=water_surface,
            surfacecolor=water_depth,
            colorscale=[
                [0.0, "rgba(30, 144, 255, 0.72)"],
                [0.55, "rgba(0, 90, 200, 0.85)"],
                [1.0, "rgba(220, 40, 40, 0.90)"],
            ],
            cmin=flood_threshold_m,
            cmax=max(0.45, float(baseline["max_depth_m"])),
            colorbar=dict(title="Water Depth (m)", x=0.92),
            name="Waterlogged Zone",
            showscale=True,
        )
    )

    # Extruded synthetic campus buildings flanking the road corridor
    if show_buildings:
        buildings = [
            # (x0_frac, x1_frac, y0_frac, y1_frac, height_m, color, label)
            (0.10, 0.28, 0.14, 0.34, 1.35, "#d8cbb8", "Academic Block A (Synthetic)"),
            (0.36, 0.56, 0.12, 0.30, 1.75, "#c9b79c", "Department Wing (Synthetic)"),
            (0.66, 0.88, 0.16, 0.38, 1.55, "#dfd3c3", "Hostel / Bhawan Block (Synthetic)"),
            (0.12, 0.30, 0.66, 0.86, 1.25, "#cbbba0", "Utility Block (Synthetic)"),
            (0.68, 0.88, 0.68, 0.88, 1.60, "#d4c4ae", "Activity Centre (Synthetic)"),
        ]
        for x0f, x1f, y0f, y1f, h, col, label in buildings:
            x0, x1 = x0f * extent_m, x1f * extent_m
            y0, y1 = y0f * extent_m, y1f * extent_m
            ix0, ix1 = int(x0f * (grid_size - 1)), int(x1f * (grid_size - 1))
            iy0, iy1 = int(y0f * (grid_size - 1)), int(y1f * (grid_size - 1))
            base_z = float(np.median(dem[iy0 : iy1 + 1, ix0 : ix1 + 1]))
            add_extruded_building(fig_3d, x0, x1, y0, y1, base_z, h, col, label)

    fig_3d.update_layout(
        title=(
            f"Synthetic Campus Zone ({grid_size * grid.cell_size_m:.0f}m × "
            f"{grid_size * grid.cell_size_m:.0f}m) — Orbit / Zoom"
        ),
        scene=dict(
            xaxis_title="East (m)",
            yaxis_title="North (m)",
            zaxis_title="Elevation (m)",
            aspectratio=dict(x=1, y=1, z=0.45),
        ),
        height=620,
        margin=dict(l=0, r=0, t=40, b=0),
    )
    st.plotly_chart(fig_3d, width="stretch")

with tab_compare:
    c_left, c_right = st.columns(2)

    with c_left:
        st.subheader("Baseline (No Upgrades)")
        fig_base = go.Figure(
            data=go.Heatmap(
                z=baseline["water_depth_m"],
                colorscale="Blues",
                colorbar=dict(title="Depth (m)"),
                zmin=0,
                zmax=max(0.25, baseline["max_depth_m"]),
            )
        )
        fig_base.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_base, width="stretch")

    with c_right:
        st.subheader("With Selected Drainage Upgrades")
        fig_upg = go.Figure(
            data=go.Heatmap(
                z=upgraded["water_depth_m"],
                colorscale="Blues",
                colorbar=dict(title="Depth (m)"),
                zmin=0,
                zmax=max(0.25, baseline["max_depth_m"]),
            )
        )
        fig_upg.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_upg, width="stretch")

    summary_df = pd.DataFrame(
        {
            "Metric": [
                "Flooded Area (%)",
                "Max Water Depth (m)",
                "Effective Runoff (mm/hr)",
                "Budget (₹ Lakhs)",
            ],
            "Baseline": [
                f"{baseline['flooded_pct']:.1f}%",
                f"{baseline['max_depth_m']:.2f}",
                f"{baseline['effective_rainfall_mm_hr']:.0f}",
                "0",
            ],
            "Upgraded": [
                f"{upgraded['flooded_pct']:.1f}%",
                f"{upgraded['max_depth_m']:.2f}",
                f"{upgraded['effective_rainfall_mm_hr']:.0f}",
                f"{upgraded['budget_lakhs_inr']:.0f}",
            ],
        }
    )
    st.dataframe(summary_df, width="stretch", hide_index=True)

with tab_hydro:
    h_left, h_right = st.columns(2)

    with h_left:
        st.subheader("D8 Flow Accumulation (log scale)")
        fig_acc = go.Figure(
            data=go.Heatmap(
                z=np.log1p(upgraded["flow_accumulation"]),
                colorscale="Viridis",
                colorbar=dict(title="log(1+acc)"),
            )
        )
        fig_acc.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_acc, width="stretch")

    with h_right:
        st.subheader("Terrain Slope (%)")
        fig_slope = go.Figure(
            data=go.Heatmap(
                z=slope_pct,
                colorscale="YlOrRd",
                colorbar=dict(title="Slope (%)"),
            )
        )
        fig_slope.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_slope, width="stretch")

st.divider()
st.info(
    "**Governance Note:** This Phase 1 build uses synthetic grids only (`data_source='synthetic'`), "
    "keeps raw DEMs and generated rasters out of Git, and treats `EPSG:32643` as provisional until "
    "the official IITR study-area boundary is finalized."
)
