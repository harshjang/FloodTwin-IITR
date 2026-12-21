"""Interactive 3D FloodTwin-IITR Dashboard (Real Copernicus GLO-30 DEM + OSM + Impact Engine)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from geospatial.dem_loader import load_real_dem
from geospatial.osm_loader import load_osm_geojson
from geospatial.terrain import PROVISIONAL_CRS, compute_slope_percent, generate_synthetic_campus_dem
from hydrology.d8_flow import AVAILABLE_UPGRADES, simulate_waterlogging
from hydrology.dem_conditioning import fill_depressions_priority_flood
from hydrology.impact import assess_osm_impact
from hydrology.optimizer import optimize_drainage_upgrades

RISK_COLORS = {
    "Safe": "#d8cbb8",
    "Low": "#f2c94c",
    "Moderate": "#f2994a",
    "Severe": "#eb5757",
}


@st.cache_data
def get_osm_data(geojson_path: str) -> dict:
    return load_osm_geojson(geojson_path)


@st.cache_data
def get_real_dem(tif_path: str, geojson_path: str, grid_size: int) -> np.ndarray:
    dem, _ = load_real_dem(tif_path=tif_path, geojson_path=geojson_path, rows=grid_size, cols=grid_size)
    return dem


def add_extruded_building(
    fig: go.Figure,
    x0: float, x1: float, y0: float, y1: float,
    base_z: float, height: float, color: str, name: str,
) -> None:
    top_z = base_z + height
    xs = [x0, x1, x1, x0, x0, x1, x1, x0]
    ys = [y0, y0, y1, y1, y0, y0, y1, y1]
    zs = [base_z, base_z, base_z, base_z, top_z, top_z, top_z, top_z]
    i = [0, 0, 4, 4, 0, 0, 1, 1, 2, 2, 3, 3]
    j = [1, 2, 5, 6, 1, 5, 2, 6, 3, 7, 0, 4]
    k = [2, 3, 6, 7, 5, 4, 6, 5, 7, 6, 4, 7]
    fig.add_trace(
        go.Mesh3d(
            x=xs, y=ys, z=zs, i=i, j=j, k=k,
            color=color, opacity=0.95, name=name,
            hoverinfo="name", showlegend=False,
        )
    )


def add_osm_polygon_building(
    fig: go.Figure,
    xs: np.ndarray, ys: np.ndarray,
    base_z: float, height: float, color: str, name: str,
) -> None:
    if len(xs) < 4:
        return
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
    for idx in range(n):
        nxt = (idx + 1) % n
        i_idx.extend([idx, nxt])
        j_idx.extend([nxt, nxt + n])
        k_idx.extend([idx + n, idx + n])
    for idx in range(1, n - 1):
        i_idx.append(n)
        j_idx.append(n + idx)
        k_idx.append(n + idx + 1)
    fig.add_trace(
        go.Mesh3d(
            x=vx, y=vy, z=vz, i=i_idx, j=j_idx, k=k_idx,
            color=color, opacity=0.92, name=name,
            hoverinfo="name", showlegend=False,
        )
    )


def sample_dem_z(dem: np.ndarray, x: float, y: float, extent_x: float, extent_y: float) -> float:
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
    f"Provisional CRS: `{PROVISIONAL_CRS}` · Supports Synthetic DEM & Real Copernicus GLO-30 DEM + OSM"
)

st.sidebar.header("Simulation Controls")

data_source = st.sidebar.radio(
    "Campus Data Source",
    options=["Synthetic Campus", "Real IIT Roorkee (DEM + OSM)"],
    index=1,
    help="Toggle between synthetic test terrain and real Copernicus GLO-30 DEM + OSM footprints.",
)

rainfall_mm_hr = st.sidebar.slider(
    "Rainfall Intensity (mm/hr)",
    min_value=10,
    max_value=180,
    value=95,
    step=5,
)

flood_threshold_m = st.sidebar.slider(
    "Waterlogging Threshold (m)",
    min_value=0.02,
    max_value=0.30,
    value=0.08,
    step=0.02,
)

show_buildings = st.sidebar.checkbox("Show 3D Campus Buildings", value=True)
condition_dem = st.sidebar.checkbox(
    "Condition DEM (Priority-Flood)",
    value=True,
    help="Fills artificial satellite noise pits (Barnes et al. 2014) so D8 flow routes continuously to outlets.",
)
grid_size = st.sidebar.selectbox("DEM Grid Size", options=[30, 40, 50], index=1)
seed = st.sidebar.number_input("Synthetic Terrain Seed", min_value=1, max_value=999, value=42, step=1)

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

osm_data = None
osm_path = REPO_ROOT / "data" / "iitr_zone.geojson"
dem_path = REPO_ROOT / "data" / "iitr_dem.tif"
use_osm = data_source == "Real IIT Roorkee (DEM + OSM)"
using_real_dem = False

if use_osm:
    if osm_path.exists():
        osm_data = get_osm_data(str(osm_path))
    else:
        st.warning("`data/iitr_zone.geojson` not found. Falling back to **Synthetic Campus**.")
        use_osm = False

if use_osm and dem_path.exists():
    dem = get_real_dem(str(dem_path), str(osm_path), int(grid_size))
    cell_size_m = max(
        (osm_data["bounds"][1] - osm_data["bounds"][0]) / max(grid_size - 1, 1),
        (osm_data["bounds"][3] - osm_data["bounds"][2]) / max(grid_size - 1, 1),
    )
    using_real_dem = True
else:
    if use_osm and not dem_path.exists():
        st.info("`data/iitr_dem.tif` not found — using synthetic DEM beneath real OSM footprints.")
    grid = generate_synthetic_campus_dem(rows=grid_size, cols=grid_size, seed=int(seed))
    dem = grid.dem
    cell_size_m = grid.cell_size_m

if condition_dem:
    dem, _fill_depth = fill_depressions_priority_flood(dem)
slope_pct = compute_slope_percent(dem, cell_size_m=cell_size_m)

baseline = simulate_waterlogging(
    dem,
    rainfall_mm_hr=float(rainfall_mm_hr),
    selected_upgrades=[],
    flood_threshold_m=float(flood_threshold_m),
    cell_size_m=cell_size_m,
)
upgraded = simulate_waterlogging(
    dem,
    rainfall_mm_hr=float(rainfall_mm_hr),
    selected_upgrades=selected_upgrades,
    flood_threshold_m=float(flood_threshold_m),
    cell_size_m=cell_size_m,
)

buildings_df, roads_df = pd.DataFrame(), pd.DataFrame()
building_risks, road_submerged = [], []
if use_osm and osm_data is not None:
    buildings_df, roads_df, building_risks, road_submerged = assess_osm_impact(
        osm_data, upgraded["water_depth_m"], float(flood_threshold_m)
    )

col1, col2, col3, col4, col5 = st.columns(5)
flood_delta = upgraded["flooded_pct"] - baseline["flooded_pct"]
depth_delta = upgraded["max_depth_m"] - baseline["max_depth_m"]

col1.metric("Flooded Area", f"{upgraded['flooded_pct']:.1f}%", delta=f"{flood_delta:+.1f}%", delta_color="inverse")
col2.metric("Max Depth", f"{upgraded['max_depth_m']:.2f} m", delta=f"{depth_delta:+.2f} m", delta_color="inverse")
col3.metric("Budget Used", f"₹{upgraded['budget_lakhs_inr']:.0f} L")

if use_osm and not buildings_df.empty:
    at_risk = int((buildings_df["Risk Level"] != "Safe").sum())
    sub_roads = int((roads_df["Status"] == "Submerged").sum())
    col4.metric("Buildings at Risk", f"{at_risk} / {len(buildings_df)}")
    col5.metric("Submerged Roads", f"{sub_roads} / {len(roads_df)}")
else:
    col4.metric("Effective Runoff", f"{upgraded['effective_rainfall_mm_hr']:.0f} mm/hr")
    col5.metric("DEM Source", "Real COP30" if using_real_dem else "Synthetic")

tab_3d, tab_impact, tab_compare, tab_hydro = st.tabs(
    ["3D Digital Twin", "Impact Report", "Before vs. After", "Hydrology & Slope Layers"]
)

with tab_3d:
    if use_osm and osm_data is not None:
        x_min, x_max, y_min, y_max = osm_data["bounds"]
        extent_x = max(x_max - x_min, 1.0)
        extent_y = max(y_max - y_min, 1.0)
        x_m = np.linspace(0.0, extent_x, grid_size)
        y_m = np.linspace(0.0, extent_y, grid_size)
        land_cover = np.zeros((grid_size, grid_size), dtype=np.float64)
        dem_tag = "Real Copernicus GLO-30 DEM" if using_real_dem else "Synthetic DEM"
        scene_title = (
            f"IIT Roorkee ({dem_tag} · {dem.min():.1f}–{dem.max():.1f} m) · "
            f"{len(osm_data['buildings'])} buildings, {len(osm_data['roads'])} roads"
        )
    else:
        extent_x = (grid_size - 1) * cell_size_m
        extent_y = extent_x
        x_m = np.arange(grid_size) * cell_size_m
        y_m = np.arange(grid_size) * cell_size_m
        land_cover = np.zeros((grid_size, grid_size), dtype=np.float64)
        y_idx, x_idx = np.mgrid[0:grid_size, 0:grid_size]
        road_center = grid_size * 0.52
        land_cover[np.abs(y_idx - road_center) <= max(1.5, grid_size * 0.05)] = 1.0
        land_cover[(np.abs(x_idx - grid_size * 0.38) <= 1.2) & (y_idx > road_center)] = 1.0
        scene_title = f"Synthetic Campus Zone ({grid_size * cell_size_m:.0f}m × {grid_size * cell_size_m:.0f}m)"

    fig_3d = go.Figure()
    fig_3d.add_trace(
        go.Surface(
            x=x_m, y=y_m, z=dem, surfacecolor=land_cover,
            colorscale=[[0.0, "#4f7d4a"], [0.49, "#6a9955"], [0.5, "#474c54"], [1.0, "#5c636e"]],
            cmin=0.0, cmax=1.0, name="Campus Terrain", showscale=False,
        )
    )

    water_depth = upgraded["water_depth_m"]
    water_surface = np.where(water_depth >= flood_threshold_m, dem + water_depth, np.nan)
    fig_3d.add_trace(
        go.Surface(
            x=x_m, y=y_m, z=water_surface, surfacecolor=water_depth,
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
        safe_x, safe_y, safe_z = [], [], []
        sub_x, sub_y, sub_z = [], [], []
        for road, is_sub in zip(osm_data["roads"], road_submerged):
            xs = road["x"] - x_min
            ys = road["y"] - y_min
            zs = [sample_dem_z(dem, float(x), float(y), extent_x, extent_y) + 0.15 for x, y in zip(xs, ys)]
            if is_sub:
                sub_x.extend(xs.tolist() + [None])
                sub_y.extend(ys.tolist() + [None])
                sub_z.extend(zs + [None])
            else:
                safe_x.extend(xs.tolist() + [None])
                safe_y.extend(ys.tolist() + [None])
                safe_z.extend(zs + [None])

        fig_3d.add_trace(go.Scatter3d(
            x=safe_x, y=safe_y, z=safe_z, mode="lines",
            line=dict(color="#3a3f47", width=3), name="Below Threshold", hoverinfo="skip",
        ))
        fig_3d.add_trace(go.Scatter3d(
            x=sub_x, y=sub_y, z=sub_z, mode="lines",
            line=dict(color="#ff3b30", width=5), name="Submerged Roads", hoverinfo="skip",
        ))

        if show_buildings:
            for bldg, risk in zip(osm_data["buildings"], building_risks):
                xs = bldg["x"] - x_min
                ys = bldg["y"] - y_min
                cx, cy = float(np.mean(xs)), float(np.mean(ys))
                base_z = sample_dem_z(dem, cx, cy, extent_x, extent_y)
                vis_height = float(np.clip(bldg["height"] * 0.25, 1.0, 4.0))
                add_osm_polygon_building(
                    fig_3d, xs, ys, base_z, vis_height,
                    color=RISK_COLORS.get(risk, "#d8cbb8"),
                    name=f"{bldg['name']} ({risk})",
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
            aspectratio=dict(x=1, y=1, z=0.28 if use_osm else 0.45),
        ),
        height=620,
        margin=dict(l=0, r=0, t=40, b=0),
        legend=dict(x=0.02, y=0.98, bgcolor="rgba(0,0,0,0.45)"),
    )
    st.plotly_chart(fig_3d, width="stretch")

with tab_impact:
    if not use_osm or buildings_df.empty:
        st.info("Switch **Campus Data Source** in the sidebar to **Real IIT Roorkee (DEM + OSM)** to inspect building and road risk.")
    else:
        r_left, r_right = st.columns(2)
        with r_left:
            st.subheader("Building Flood-Risk Assessment")
            only_at_risk = st.checkbox("Show only at-risk buildings", value=False)
            view_bldgs = buildings_df[buildings_df["Risk Level"] != "Safe"] if only_at_risk else buildings_df
            st.dataframe(view_bldgs, width="stretch", hide_index=True, height=380)
            st.download_button(
                label="Download Buildings Report (CSV)",
                data=buildings_df.to_csv(index=False).encode("utf-8"),
                file_name="floodtwin_iitr_building_risk.csv",
                mime="text/csv",
            )
        with r_right:
            st.subheader("Road Network Passability")
            only_submerged = st.checkbox("Show only submerged roads", value=False)
            view_roads = roads_df[roads_df["Status"] == "Submerged"] if only_submerged else roads_df
            st.dataframe(view_roads, width="stretch", hide_index=True, height=380)
            st.download_button(
                label="Download Roads Report (CSV)",
                data=roads_df.to_csv(index=False).encode("utf-8"),
                file_name="floodtwin_iitr_road_status.csv",
                mime="text/csv",
            )

with tab_compare:
    c_left, c_right = st.columns(2)
    with c_left:
        st.subheader("Baseline (No Upgrades)")
        fig_base = go.Figure(data=go.Heatmap(
            z=baseline["water_depth_m"], colorscale="Blues",
            colorbar=dict(title="Depth (m)"), zmin=0, zmax=max(0.25, baseline["max_depth_m"]),
        ))
        fig_base.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_base, width="stretch")
    with c_right:
        st.subheader("With Selected Drainage Upgrades")
        fig_upg = go.Figure(data=go.Heatmap(
            z=upgraded["water_depth_m"], colorscale="Blues",
            colorbar=dict(title="Depth (m)"), zmin=0, zmax=max(0.25, baseline["max_depth_m"]),
        ))
        fig_upg.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_upg, width="stretch")

    summary_df = pd.DataFrame({
        "Metric": ["Flooded Area (%)", "Max Water Depth (m)", "Effective Runoff (mm/hr)", "Budget (₹ Lakhs)"],
        "Baseline": [
            f"{baseline['flooded_pct']:.1f}%", f"{baseline['max_depth_m']:.2f}",
            f"{baseline['effective_rainfall_mm_hr']:.0f}", "0",
        ],
        "Upgraded": [
            f"{upgraded['flooded_pct']:.1f}%", f"{upgraded['max_depth_m']:.2f}",
            f"{upgraded['effective_rainfall_mm_hr']:.0f}", f"{upgraded['budget_lakhs_inr']:.0f}",
        ],
    })
    st.dataframe(summary_df, width="stretch", hide_index=True)

    st.divider()
    st.caption("Note: simulate_waterlogging uses heuristic depth and fixed intervention reductions without a mass-balance model. Outputs are for exploratory visualization only, not safety or operational use.")
    st.subheader("Budget Optimizer")
    total_possible = int(sum(u.cost_lakhs_inr for u in AVAILABLE_UPGRADES.values()))
    max_budget = st.slider(
        "Max Budget (₹ Lakhs)",
        min_value=0,
        max_value=max(total_possible, 10),
        value=min(25, max(total_possible, 10)),
        step=1,
    )
    opt = optimize_drainage_upgrades(
        dem,
        rainfall_mm_hr=float(rainfall_mm_hr),
        max_budget_lakhs=float(max_budget),
        flood_threshold_m=float(flood_threshold_m),
        cell_size_m=cell_size_m,
    )
    o1, o2, o3, o4 = st.columns(4)
    o1.metric("Optimal Cost", f"₹{opt['cost_lakhs_inr']:.0f} L")
    o2.metric("Optimal Flooded Area", f"{opt['flooded_pct']:.1f}%")
    o3.metric("Optimal Max Depth", f"{opt['max_depth_m']:.2f} m")
    o4.metric("Selected Upgrades", str(len(opt["selected_keys"])))
    if opt["selected_names"]:
        st.success("**Best combination within budget:** " + " + ".join(opt["selected_names"]))
    else:
        st.info("Budget too low for any drainage upgrade (baseline only).")

with tab_hydro:
    h_left, h_right = st.columns(2)
    with h_left:
        st.subheader("D8 Flow Accumulation (log scale)")
        fig_acc = go.Figure(data=go.Heatmap(
            z=np.log1p(upgraded["flow_accumulation"]), colorscale="Viridis", colorbar=dict(title="log(1+acc)"),
        ))
        fig_acc.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_acc, width="stretch")
    with h_right:
        st.subheader("Terrain Slope (%)")
        fig_slope = go.Figure(data=go.Heatmap(
            z=slope_pct, colorscale="YlOrRd", colorbar=dict(title="Slope (%)"),
        ))
        fig_slope.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_slope, width="stretch")

st.divider()
st.info(
    "**Data Attribution:** Real elevation powered by **Copernicus Global DEM (GLO-30)** via OpenTopography; "
    "building footprints and road networks sourced from **OpenStreetMap (Overpass Turbo)**."
)
