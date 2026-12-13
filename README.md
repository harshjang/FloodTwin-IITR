# FloodTwin IITR — End-to-End Implementation Proposal

## 1. Problem Statement & Objective
Flood-risk decision-making often suffers from disconnected workflows where terrain preprocessing, hydrological runoff estimation, inundation mapping, and spatial visualization exist in isolated tools. 

This proposal outlines an end-to-end, reproducible **Flood-Risk & Flood-Impact Digital Twin prototype** aligned with FloodTwin IITR governance principles. The system will ingest open hydro-meteorological and terrain datasets, simulate rainfall-runoff and inundation scenarios, quantify exposed infrastructure, and present results through an interpretable web spatial interface—clearly distinguishing observed baselines from simulated scenarios.

---

## 2. Candidate Study Area & Open Datasets
*(Note: Final study area and authoritative datasets will be confirmed against the approved project brief prior to production runs.)*

* **Candidate Benchmark Basin:** Solani / Upper Ganga sub-basin (Roorkee–Haridwar corridor) or an approved open-benchmark catchment with clear elevation gradients and drainage networks.
* **Terrain & Hydrography (`geospatial/`):** Copernicus GLO-30 DEM (30m), HydroSHEDS / OpenStreetMap drainage networks.
* **Hydro-Meteorological Forcing (`hydrology/`):** Historical daily/sub-daily rainfall records (CHIRPS / ERA5-Land) and synthetic design-storm scenarios (e.g., 10-yr, 25-yr, 50-yr, 100-yr return periods).
* **Exposure & Impact Layers (`data/`):** OpenStreetMap road networks, buildings, and land-use/land-cover (ESA WorldCover) for impact overlay.
* **Data Governance:** No raw, large, or restricted datasets will be committed to Git. All inputs will be tracked via metadata manifests (`data/`) documenting source, retrieval date, license, spatial resolution, CRS, and known limitations.

---

## 3. Proposed Architecture & Technical Stack

| Module | Directory | Technical Approach & Tools |
| :--- | :--- | :--- |
| **Geospatial Pipeline** | `geospatial/` | Automated DEM pit-filling, D8 flow direction/accumulation, watershed delineation, and CRS standardization (`EPSG:4326` / local UTM) using `Rasterio`, `GeoPandas`, `PyProj`, and `WhiteboxTools`. |
| **Hydrological Model** | `hydrology/` | Event-based rainfall-runoff modeling using the **SCS Curve Number (SCS-CN)** method coupled with a **Synthetic Unit Hydrograph** (`NumPy`, `SciPy`, `Pandas`) to estimate peak discharge ($Q_p$) and runoff volume across rainfall scenarios. |
| **Flood Inundation & Impact** | `flood-modelling/` | **Height Above Nearest Drainage (HAND)** terrain-indexed inundation modeling paired with stage-discharge rating curves to generate flood-depth rasters and flood-extent polygons, cross-checked with a **Random Forest** flood-susceptibility baseline (`scikit-learn`). |
| **Service & API Layer** | `backend/` | RESTful API built with **FastAPI** serving scenario metadata, GeoJSON flood extents, depth statistics, and exposure impact summaries (affected road length and built-up area). |
| **Interactive Spatial UI** | `frontend/` | Web dashboard using **React (Vite) + MapLibre GL JS** featuring 3D terrain visualization, rainfall/return-period scenario selectors, layer opacity controls, and explicit simulation disclaimers. |
| **Verification & Testing** | `tests/` | Automated `pytest` suite verifying CRS consistency, mass/water-balance sanity checks, schema validation, and API endpoint responses. |

---

## 4. 20-Day Phased Implementation Plan

* **Phase 1 — Foundation & Geospatial Pipeline (Days 1–5):**
  * Configure dataset manifests in `data/` and document data provenance in `docs/`.
  * Build reproducible DEM conditioning, watershed delineation, and HAND raster generation scripts in `geospatial/`.
* **Phase 2 — Hydrology & Flood Modelling Engine (Days 6–11):**
  * Implement SCS-CN rainfall-runoff scripts in `hydrology/` for baseline and synthetic storm scenarios.
  * Implement flood-depth mapping, vector extent extraction, and infrastructure exposure intersection in `flood-modelling/`.
  * Write unit and physical sanity tests in `tests/`.
* **Phase 3 — Backend API & Spatial Frontend (Days 12–17):**
  * Build FastAPI endpoints in `backend/` to serve scenario outputs and impact metrics.
  * Build interactive map visualization in `frontend/` with scenario comparison, legend clarity (observed vs. modeled), and responsible-communication banners.
* **Phase 4 — Validation, Documentation & Hardening (Days 18–20):**
  * Validate modeled flood extents against historical flood inventory / satellite water masks (e.g., Sentinel-1 NDWI/SAR benchmark) and document uncertainty/limitations in `docs/`.
  * Finalize end-to-end reproducibility scripts and test coverage.

---

## 5. Validation Plan & Scientific Integrity
1. **Spatial & Physical Checks:** Automated verification of raster alignment, CRS consistency, and non-negative runoff/depth mass balance.
2. **Historical Benchmarking:** Compare simulated flood extents against documented historical flood footprints (e.g., India Flood Inventory / Sentinel-1 derived inundation masks) using **IoU (Intersection over Union)** and **F1-score**.
3. **Responsible Communication:** All UI views and API responses will explicitly label outputs as *research scenario simulations* and state that they do not constitute official flood warnings or forecasts.

---

## 6. Expected Deliverables
* Reproducible Python pipelines for geospatial preprocessing, hydrological runoff, and HAND-based inundation modeling.
* Documented data manifests and validation report in `docs/`.
* FastAPI backend service + interactive web GIS frontend for exploring flood scenarios and infrastructure impact.
* Automated `pytest` test suite covering data, model logic, and API contracts.