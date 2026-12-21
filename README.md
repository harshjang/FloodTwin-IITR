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

## Implementation Proposal: Pluvial Flood Modelling, Drainage Scenario Analysis & 3D Visualisation

> **Proposal status:** Provisional implementation plan submitted for mentor review. Final study-area boundaries, authoritative datasets, vertical datum, modelling fidelity, deployment target, and stack selections remain open until confirmed in the approved project brief and recorded as ADRs in `docs/decisions/`.

### 1. Problem Addressed
Campus- and zone-scale pluvial flooding is driven by localized terrain depressions, drainage bottlenecks, and time-varying rainfall intensity. Static inundation maps rarely communicate how ponding evolves across a storm or how targeted drainage interventions compare against a baseline under identical forcing. This contribution proposes a traceable, decision-support workflow—from documented terrain/rainfall inputs through mass-conserving 2D runoff modelling to an interpretable 3D spatial interface—strictly framed as an exploratory tool rather than an official flood warning.

### 2. Intended Approach & Architectural Alignment
To preserve separation of concerns across the repository's six provisional layers (while keeping raw inputs, processed inputs, model configurations, outputs, and visualisations cleanly separated):

- **Data Ingestion & Geospatial Foundation (`data/`, `geospatial/`):** Documented preprocessing and provenance manifests preserving units, CRS, vertical datum, temporal alignment, source identifiers, licence, resolution, and processing lineage.
- **Hydrology & Flood Modelling (`hydrology/`, `flood-modelling/`):** A double-precision, mass-conserving 2D diffusive-wave pluvial runoff module paired with a budget-constrained submodular drainage-placement optimizer. Every run will be reproducible from a versioned parameter manifest and will report a full 5-term water-budget ledger (rainfall inflow, infiltration, drainage removal, surface storage, and boundary outflow).
- **Compute Strategy & Orchestration (`backend/`, `docs/decisions/`):** Heavy geospatial preprocessing stays offline/outside the browser. For lightweight, interactive zone-scale exploration (e.g., ~30 m grid), an off-thread Web Worker execution mode is proposed (to be justified and reviewed via an ADR) to provide responsive scenario feedback with zero server overhead, while keeping the solver interface decoupled from the UI so higher-resolution or batch simulations can run in `backend/` without frontend rewrites.
- **Frontend & Visualisation (`frontend/`):** A decluttered spatial interface (provisionally React, TypeScript, Three.js) featuring a smooth depth-ramped water overlay with an explicit threshold legend, road ribbons highlighting flooded segments, a synchronized 1-click **Baseline vs. With-Drains** comparison at identical rainfall and timestamps, a cell-level inspector, and collapsible audit/assumptions drawers that visually distinguish modelled/synthetic outputs from observed records.

### 3. Data & Tools Needed
- **Tools (Provisional, subject to ADR approval):** TypeScript, React, Three.js, Vite, Web Workers, and Vitest for unit/numerical verification (plus Python/GDAL or documented scripts for offline geospatial preparation as confirmed by the brief).
- **Data Governance:** Open or mentor-approved DEMs, building/road vector layers, and representative historical or design-storm rainfall series. In accordance with `data/README.md`, no raw, large, licensed, or restricted datasets will be committed to Git; only dataset manifests, schemas, and reproducible local processing scripts will be versioned.

### 4. Verification & Validation Plan
The workflow will explicitly separate **numerical verification**, **modelling assumptions**, and **empirical validation**:

- **Numerical Verification (`tests/`):** Automated test suite asserting mass-balance closure across all five water-budget terms, boundary-condition handling, and deterministic reproducibility from parameter manifests.
- **Uncertainty & Sensitivity Disclosure:** Explicit UI and documentation disclosures covering grid-resolution limits (zone-scale ponding vs. street-curb depth), exact flooded-area denominators, assumed drain capacities/unit costs, and `±50%` drain-capacity sensitivity checks around intervention metrics.
- **Empirical Validation (Pending Brief & Data Clearance):** Spatial alignment checks against authoritative basemaps and comparison against independent observed waterlogging records once cleared datasets are confirmed in the project brief. No model output will be labelled validated until empirical evidence is recorded.

### 5. Expected Outputs & Phased PR Plan
Once my personal branch is created, work will be delivered in small, reviewable PRs:
1. **Architecture & Data Governance:** Provisional ADRs (`docs/decisions/`) for compute strategy/stack plus dataset manifests and CRS/vertical-datum processing utilities (`geospatial/`, `data/`).
2. **Core Solver & Verification Tests:** Decoupled 2D diffusive-wave engine, parameter manifests, 5-term mass-balance audit, and automated test suite (`flood-modelling/`, `hydrology/`, `tests/`).
3. **Optimization & Sensitivity Module:** Budget-constrained drain optimizer with `±50%` capacity sensitivity runs (`flood-modelling/`).
4. **3D Scenario Interface:** Smooth threshold-ramped water rendering, flooded road ribbons, synchronized Baseline vs. With-Drains toggle, and Audit & Limits drawers (`frontend/`, `docs/`).

## Initial Implementation Proposal: Govind Bhawan Flood Digital Twin

### 1. Study Area

The initial implementation of FloodTwin IITR will focus on a selected area around Govind Bhawan at IIT Roorkee. Starting with a smaller geographical region will allow us to develop and test the flood-modelling and visualization workflows before expanding to larger areas.

### 2. Proposed Objectives

- Develop a 3D representation of the selected study area.
- Visualize terrain elevation and surrounding geographical features.
- Explore potential rainfall-induced water accumulation and flood scenarios.
- Identify potentially affected buildings and surrounding areas.
- Provide an interactive interface for exploring different flood scenarios.

### 3. Data Requirements

The proposed implementation may require:

- Digital Elevation Model (DEM) data.
- Building footprints and geographical boundaries.
- Drainage and surface-water information.
- Rainfall and relevant meteorological data.
- Available historical flood or waterlogging observations.

The availability, accuracy and suitability of these datasets will be evaluated before modelling.

### 4. Proposed Technology Stack

- Frontend: React
- 3D Visualization: Three.js
- Backend: Python and FastAPI
- Geospatial Processing: GeoPandas and Rasterio
- Numerical Processing: NumPy

The final technology choices will be confirmed during project development.
