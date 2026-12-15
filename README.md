# FloodTwin IITR

**A collaborative flood-risk and flood-impact digital-twin project.**

FloodTwin IITR is the working repository for the team's flood-twin research and development. It is intended to bring together trusted geospatial and hydro-meteorological inputs, terrain and drainage information, hydrological / hydraulic analysis, flood-extent products, and an interpretable spatial interface for exploring flood scenarios and potential impacts.

> **Scope note:** This repository begins as a governed project scaffold. The exact study area, authoritative datasets, modelling choices, validation approach, deployment target, and final deliverables must be confirmed in the approved project brief before implementation decisions are treated as final.

## Project principles

- **Evidence first:** document source, date, licence, resolution, coordinate reference system, processing history, and limitations for every dataset.
- **Reproducibility:** prefer documented scripts and repeatable processing over undocumented manual edits.
- **Separation of concerns:** keep the user interface, services, geospatial processing, hydrology, and flood-modelling workflows independently understandable.
- **Validation:** distinguish observed data, modelled outputs, assumptions, and illustrative visualisations.
- **Responsible communication:** do not present a scenario or model output as an official warning or guaranteed prediction.
- **Protected collaboration:** contributors work through forks / feature branches and reviewed pull requests; `main` is the protected project baseline.

## Repository layout

```text
.github/             Pull-request guidance, issue templates, CODEOWNERS
backend/             API and service layer (implementation to be selected)
docs/                Project brief, architecture, data, methods and decisions
frontend/            User-facing application (implementation to be selected)
hydrology/           Catchment, rainfall-runoff and hydrological workflows
geospatial/          CRS, terrain, drainage, raster/vector and spatial workflows
flood-modelling/     Inundation modelling, scenarios and model validation
data/               Dataset manifests and local-only data folders
tests/               Unit, integration and validation tests
scripts/             Repository bootstrap and mentor utilities
```

Large, licensed, confidential, or source-restricted datasets must not be committed to Git. Follow [`data/README.md`](data/README.md).

## Getting started

1. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) before making changes.
2. Read [`docs/project-overview.md`](docs/project-overview.md) and [`docs/architecture.md`](docs/architecture.md).
3. This is a public repository: anyone can inspect and fork it. Contributors do not need write access to submit pull requests. Keep write permissions limited to trusted maintainers.
4. Use the bootstrap script in `scripts/` only when creating the new remote repository from this scaffold. See [`docs/REPOSITORY_SETUP.md`](docs/REPOSITORY_SETUP.md).

## Current status

- [x] Initial repository governance and folder structure drafted
- [x] Contribution and review workflow documented
- [x] Windows bootstrap and protection-verification scripts prepared
- [ ] Canonical project brief reviewed and approved
- [ ] Study area, datasets, CRS and validation plan documented
- [ ] Technical stack and interfaces selected
- [ ] First end-to-end validated workflow implemented

## Important documents

- [Contribution workflow](CONTRIBUTING.md)
- [Mentor playbook](docs/mentor-playbook.md)
- [Repository setup and protection](docs/REPOSITORY_SETUP.md)
- [Project overview](docs/project-overview.md)
- [Architecture](docs/architecture.md)
- [Data governance](data/README.md)
- [Security policy](SECURITY.md)

## Ownership and licensing

The repository is public, but no open-source licence is included. Public visibility does not grant permission to reuse, redistribute, or relicense the code; absent a licence, default copyright applies. Project ownership, institutional permissions, third-party data terms, and publication rights must be confirmed before additional material is added. See [`docs/IP_AND_LICENSE.md`](docs/IP_AND_LICENSE.md).


---

---

## Contributor Proposal — Shivang (`@shivangy16`)

### 1. Wider Architecture Context & Scoped First Deliverable
FloodTwin IITR spans six core workstreams (`geospatial/`, `hydrology/`, `flood-modelling/`, `backend/`, `frontend/`, and `tests/`). Rather than implementing the entire end-to-end platform in one step, my **first implementation deliverable** focuses strictly on **Phase 1: Reproducible Geospatial & Terrain Preprocessing (`geospatial/`)**.

This foundational workstream ingests elevation inputs, enforces CRS and unit consistency, resolves topographic sinks, and produces hydrologically conditioned terrain rasters that downstream `hydrology/` and `flood-modelling/` modules require.

---

### 2. First Deliverable Specification (`geospatial/` Pipeline)

* **Study-Area Coverage *(No real study area selected yet)*:**
  * No real catchment or basin boundary is assumed or claimed as approved. Initial development and verification will run exclusively on **synthetic terrain grids** until the official FloodTwin IITR project brief fixes the canonical study boundary and approved datasets.
* **Proposed CRS & Units *(Provisional — checked dynamically, never silently hardcoded)*:**
  * Provisional Projected Coordinate Reference System: **WGS 84 / UTM Zone 43N (`EPSG:32643`)** (appropriate for longitudes west of $78^\circ\text{E}$, such as the Roorkee region at $\approx 77.9^\circ\text{E}$), explicitly validated against the actual study-boundary extent and project CRS decision rather than silently hardcoded.
  * Spatial & Vertical Units: Horizontal cell resolution in **meters ($\text{m}$)**; elevation and depression-fill depths in **meters ($\text{m}$)**; slope in **degrees ($^\circ$)** and **dimensionless ratio ($\text{m/m}$)**.
* **Inputs & Data Sources (Provenance & License):**
  * **Synthetic Benchmark DEMs (Primary for Phase 1):** Programmatically generated NumPy/Rasterio terrain grids with known elevation gradients and artificial pits for deterministic testing.
  * **Future Observed DEM & Boundary Inputs *(Pending brief approval)*:** Once the study area is fixed, open-access DEMs (e.g., Copernicus GLO-30 / SRTM 30 m, open license) and approved basin vectors will be fetched via documented download scripts with checksum verification—never committed to Git.
* **Processing Steps:**
  1. **Validation & Reprojection:** Verify input raster CRS/units against the configured project CRS (`EPSG:32643` provisional candidate), check bounding-box extent compatibility, and reproject geographic inputs using bilinear resampling.
  2. **Depression Filling & Breach Conditioning:** Remove spurious single-cell pits and flat artifacts using `WhiteboxTools` (`fill_depressions` / `breach_depressions_least_cost`).
  3. **Hydro-Terrain Derivative Extraction:** Compute D8 flow direction (`d8_pointer`), D8 flow accumulation (`d8_flow_accumulation`), and terrain slope rasters.
  4. **Metadata Manifest Generation:** Emit a JSON provenance manifest recording input hashes, validated CRS, resolution, bounding box, and tool parameters.
* **Expected Outputs (Saved locally under `.gitignore`-excluded paths, never committed):**
  * `dem_conditioned.tif` — Hydrologically conditioned elevation raster ($\text{m}$).
  * `flow_direction.tif` & `flow_accumulation.tif` — D8 routing rasters.
  * `slope.tif` — Terrain slope raster ($\text{m/m}$).
  * `geospatial_manifest.json` — Reproducibility metadata and summary statistics.
* **Tools & Libraries:**
  * Python 3.11+, `Rasterio`, `GeoPandas`, `PyProj`, `Shapely`, `WhiteboxTools`, `NumPy`, and `pytest`.

---

### 3. Deterministic Validation Plan (`tests/test_geospatial.py`)

To distinguish **synthetic data** (programmatically generated grids with exact mathematical ground truth), **observed data** (satellite-derived DEMs once approved), and **modeled data** (conditioned DEMs and simulated flow paths), validation will include three deterministic unit tests:

1. **Test Case 1 — Synthetic Inclined Plane (Slope & D8 Flow Routing Verification):**
   * **Input (Synthetic):** A $10 \times 10$ grid ($10\text{ m}$ cell size, `EPSG:32643`) sloping uniformly from $100\text{ m}$ (North) to $91\text{ m}$ (South) with zero east-west gradient and explicit outer-border NoData/edge handling.
   * **Expected Result:** Interior cells yield a uniform slope of $0.10\text{ m/m}$; D8 flow pointers orient consistently South; D8 flow accumulation increases monotonically from North to South along interior columns in accordance with the configured `WhiteboxTools` accumulation output type and boundary convention.
2. **Test Case 2 — Synthetic Artificial Pit Filling (Hydrological Conditioning):**
   * **Input (Synthetic):** A $5 \times 5$ sloped grid containing a single central depression cell ($z = 50\text{ m}$) surrounded by higher neighbors ($z \ge 55\text{ m}$).
   * **Expected Result:** After depression filling, the central cell's elevation rises to match its lowest spill-over neighbor ($55\text{ m}$), eliminating internal sinks and restoring continuous downslope outflow.
3. **Test Case 3 — CRS & Extent Guardrail:**
   * **Input (Synthetic):** A mock raster tagged in geographic degrees (`EPSG:4326`) or outside the configured UTM zone extent.
   * **Expected Result:** The pipeline rejects silent hardcoding—either reprojecting explicitly to the validated target CRS (`EPSG:32643`) or raising a validation error when coordinates fall outside the expected zone extent—and records `units: meters` in `geospatial_manifest.json`.

**Assumptions & Limitations:**
* **Assumptions:** Synthetic test grids use regular square cells in a projected metric CRS; D8 single-flow-direction routing is appropriate for initial terrain conditioning verification.
* **Limitations:** Synthetic grids validate algorithmic correctness and CRS guardrails only—they do not capture real-world DEM noise, urban drainage structures, or floodplain complexity until an approved study area and DEM are introduced.