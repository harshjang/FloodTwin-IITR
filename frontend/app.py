"""Interactive 3D FloodTwin-IITR Dashboard (Phase 1: Synthetic + Real OSM Toggle)."""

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

from geospatial.osm_loader import load_osm_geojson
from geospatial.terrain import PROVISIONAL_CRS, compute_slope_percent, generate_synthetic_campus_dem
from hydrology.d8_flow import AVAILABLE_UPGRADES, simulate_waterlogging


@st.cache_data
def get_osm_data(geojson_path: str) -> dict:
    """Cache parsed OSM buildings/roads so slider updates remain instant."""
    return load_osm_geojson(geojson_path)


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
    """Add a simple extruded 3D synthetic building block (Mesh3d) onto the terrain."""
    top_z = base_z + height
    xs = [x0, x1, x1, x0, x0, x1, x1, x0]
    ys = [y0, y0, y1, y1, y0, y0, y1, y1]
    zs = [base_z, base_z, base_z, base_z, top_z, top_z, top_z, top_z]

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


def add_osm_polygon_building(
    fig: go.Figure,
    xs: np.ndarray,
    ys: np.ndarray,
    base_z: float,
    height: float,
    color: str,
    name: str,
) -> None:
    """Extrude an arbitrary OSM polygon ring as a lightweight 3D Mesh3d."""
    if len(xs) < 4:
        return
    # Drop closing duplicate vertex if present
    if np.isclose(xs[0], xs[-1]) and np.isclose(ys[0], ys[-1]):
        xs, ys = xs[:-1], ys[:-1]
    n = len(xs)
    if n < 3:
        return

    top_z = base_z + height
    vx = np.concatenate([xs, xs])
    vy = np.concatenate([ys, ys])
    vz = np.concatenate([np.full(n, base_z), np.full(n, top_z)])

    i_idx, j_idx, k_idx = [], [], []
    # Side walls
    for idx in range(n):
        nxt = (idx + 1) % n
        i_idx.extend([idx, nxt])
        j_idx.extend([nxt, nxt + n])
        k_idx.extend([idx + n, idx + n])
    # Roof fan triangulation
    for idx in range(1, n - 1):
        i_idx.append(n)
        j_idx.append(n + idx)
        k_idx.append(n + idx + 1)

    fig.add_trace(
        go.Mesh3d(
            x=vx,
            y=vy,
            z=vz,
            i=i_idx,
            j=j_idx,
            k=k_idx,
            color=color,
            opacity=0.92,
            name=name,
            hoverinfo="name",
            showlegend=False,
        )
    )


def sample_dem_z(dem: np.ndarray, x: float, y: float, extent_x: float, extent_y: float) -> float:
    """Fast nearest-cell DEM elevation lookup for OSM coordinates."""
    rows, cols = dem.shape
    ix = int(np.clip(round((x / max(extent_x, 1e-6)) * (cols - 1)), 0, cols - 1))
    iy = int(np.clip(round((y / max(extent_y, 1e-6)) * (rows - 1)), 0, rows - 1))
    return float(dem[iy, ix])


st.set_page_config(
    page_title="FloodTwin-IITR | 3D Campus Flood Digital Twin",
    page_icon="🌊",
    layout="wide",
)

st.title("🌊 FloodTwin-IITR — 3D Campus Flood Digital Twin")
st.caption(
    f"**Phase 1 (Synthetic DEM + Optional Real OSM Geometry)** · Provisional CRS: `{PROVISIONAL_CRS}` "
    "(pending official study-boundary check per PR #13)"
)

# Sidebar controls
st.sidebar.header("Simulation Controls")

data_source = st.sidebar.radio(
    "Campus Geometry Source",
    options=["Synthetic Campus", "Real IIT Roorkee (OSM)"],
    index=0,
    help="Toggle between synthetic placeholder blocks and real buildings/roads from data/iitr_zone.geojson.",
)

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
grid_size = st.sidebar.selectbox("DEM Grid Size", options=[30, 40, 50], index=1)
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

# Load optional OSM data if selected
osm_data = None
osm_path = REPO_ROOT / "data" / "iitr_zone.geojson"
use_osm = data_source == "Real IIT Roorkee (OSM)"
if use_osm:
    if osm_path.exists():
        osm_data = get_osm_data(str(osm_path))
    else:
        st.warning(
            "`data/iitr_zone.geojson` was not found. Falling back to **Synthetic Campus** geometry."
        )
        use_osm = False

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
    if use_osm and osm_data is not None:
        x_min, x_max, y_min, y_max = osm_data["bounds"]
        extent_x = max(x_max - x_min, 1.0)
        extent_y = max(y_max - y_min, 1.0)
        x_m = np.linspace(0.0, extent_x, grid_size)
        y_m = np.linspace(0.0, extent_y, grid_size)
        land_cover = np.zeros((grid_size, grid_size), dtype=np.float64)
        scene_title = (
            f"IIT Roorkee Zone — OSM ({len(osm_data['buildings'])} buildings, "
            f"{len(osm_data['roads'])} roads) · Orbit / Zoom"
        )
    else:
        extent_x = (grid_size - 1) * grid.cell_size_m
        extent_y = extent_x
        x_m = np.arange(grid_size) * grid.cell_size_m
        y_m = np.arange(grid_size) * grid.cell_size_m
        land_cover = np.zeros((grid_size, grid_size), dtype=np.float64)
        y_idx, x_idx = np.mgrid[0:grid_size, 0:grid_size]
        road_center = grid_size * 0.52
        road_mask = np.abs(y_idx - road_center) <= max(1.5, grid_size * 0.05)
        land_cover[road_mask] = 1.0
        path_mask = (np.abs(x_idx - grid_size * 0.38) <= 1.2) & (y_idx > road_center)
        land_cover[path_mask] = 1.0
        scene_title = (
            f"Synthetic Campus Zone ({grid_size * grid.cell_size_m:.0f}m × "
            f"{grid_size * grid.cell_size_m:.0f}m) — Orbit / Zoom"
        )

    fig_3d = go.Figure()
    fig_3d.add_trace(
        go.Surface(
            x=x_m,
            y=y_m,
            z=dem,
            surfacecolor=land_cover,
            colorscale=[
                [0.0, "#4f7d4a"],
                [0.49, "#6a9955"],
                [0.5, "#474c54"],
                [1.0, "#5c636e"],
            ],
            cmin=0.0,
            cmax=1.0,
            name="Campus Terrain",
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
            colorbar=dict(title="Water Depth (m)", x=1.02),
            name="Waterlogged Zone",
            showscale=True,
        )
    )

    if use_osm and osm_data is not None:
        # Overlay real OSM road network as a single combined 3D line trace for fast rendering
        rx_all, ry_all, rz_all = [], [], []
        for road in osm_data["roads"]:
            xs = road["x"] - x_min
            ys = road["y"] - y_min
            zs = [sample_dem_z(dem, float(x), float(y), extent_x, extent_y) + 0.08 for x, y in zip(xs, ys)]
            rx_all.extend(xs.tolist() + [None])
            ry_all.extend(ys.tolist() + [None])
            rz_all.extend(zs + [None])

        fig_3d.add_trace(
            go.Scatter3d(
                x=rx_all,
                y=ry_all,
                z=rz_all,
                mode="lines",
                line=dict(color="#3a3f47", width=3),
                name="OSM Roads",
                hoverinfo="skip",
                showlegend=True,
            )
        )

        # Extrude real OSM building footprints
        if show_buildings:
            for bldg in osm_data["buildings"]:
                xs = bldg["x"] - x_min
                ys = bldg["y"] - y_min
                cx, cy = float(np.mean(xs)), float(np.mean(ys))
                base_z = sample_dem_z(dem, cx, cy, extent_x, extent_y)
                # Scale height lightly to fit synthetic terrain relief visually
                vis_height = float(np.clip(bldg["height"] * 0.12, 0.5, 2.0))
                add_osm_polygon_building(
                    fig_3d,
                    xs,
                    ys,
                    base_z,
                    vis_height,
                    color="#d8cbb8",
                    name=bldg["name"],
                )
    elif show_buildings:
        buildings = [
            (0.10, 0.28, 0.14, 0.34, 1.35, "#d8cbb8", "Academic Block A (Synthetic)"),
            (0.36, 0.56, 0.12, 0.30, 1.75, "#c9b79c", "Department Wing (Synthetic)"),
            (0.66, 0.88, 0.16, 0.38, 1.55, "#dfd3c3", "Hostel / Bhawan Block (Synthetic)"),
            (0.12, 0.30, 0.66, 0.86, 1.25, "#cbbba0", "Utility Block (Synthetic)"),
            (0.68, 0.88, 0.68, 0.88, 1.60, "#d4c4ae", "Activity Centre (Synthetic)"),
        ]
        for x0f, x1f, y0f, y1f, h, col, label in buildings:
            x0, x1 = x0f * extent_x, x1f * extent_x
            y0, y1 = y0f * extent_y, y1f * extent_y
            ix0, ix1 = int(x0f * (grid_size - 1)), int(x1f * (grid_size - 1))
            iy0, iy1 = int(y0f * (grid_size - 1)), int(y1f * (grid_size - 1))
            base_z = float(np.median(dem[iy0 : iy1 + 1, ix0 : ix1 + 1]))
            add_extruded_building(fig_3d, x0, x1, y0, y1, base_z, h, col, label)

    fig_3d.update_layout(
        title=scene_title,
        scene=dict(
            xaxis_title="East (m)",
            yaxis_title="North (m)",
            zaxis_title="Elevation (m)",
            aspectratio=dict(x=1, y=1, z=0.22 if use_osm else 0.45),
        ),
        height=620,
        margin=dict(l=0, r=0, t=40, b=0), legend=dict(x=0.02, y=0.98, bgcolor="rgba(0,0,0,0.45)"),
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
    "**Governance Note:** Elevation and D8 hydrology remain synthetic in Phase 1. "
    "When **Real IIT Roorkee (OSM)** is selected, building footprints and road lines are "
    "overlaid from `data/iitr_zone.geojson` (Overpass Turbo export) strictly for spatial context."
)

