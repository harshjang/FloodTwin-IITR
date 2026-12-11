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

## Contributor Implementation Proposal — `@bps-glory910`

### 1. Proposed Scope
- **Target Campus Zone:** Kasturba Bhawan corridor, IIT Roorkee (`lat: 29.8657 to 29.8694`, `lon: 77.8974 to 77.9019`).
- **Core Deliverable:** A lightweight, browser-based 3D Digital Twin built with Three.js that extrudes local building footprints and road networks, simulates rainfall-driven surface water accumulation across low-lying stretches, and lets users toggle drainage interventions (permeable pavement, storm drains, retention bioswales) under a simulated budget constraint.

### 2. Data & Assumptions
- **Spatial Inputs:** OpenStreetMap building polygons (`way["building"]`, `relation["building"]`) and road/footway networks (`way["highway"]`) exported via Overpass Turbo in WGS84 (`EPSG:4326`), converted to a local meter-scale Cartesian grid centered on Kasturba Bhawan.
- **Terrain & Hydrology Assumptions:** Because high-resolution LiDAR DEMs are unavailable publicly for the campus interior, the initial prototype models relative micro-topography (elevated building pads, crowned road centerlines, and low-lying roadside depressions) alongside a simplified grid-based surface runoff accumulation model rather than full 2D Saint-Venant shallow-water equations.

### 3. Validation Approach
- **Geospatial Alignment:** Cross-check extracted building footprints, courtyard cutouts, and road alignments against satellite imagery of the Kasturba Bhawan zone to verify scale and coordinate projection accuracy.
- **Hydrological Sanity & Mass-Balance Checks:** Test zero-rain, moderate-rain, and extreme-monsoon scenarios to confirm water accumulates monotonically in low-elevation sinks, conserves volume across grid cells, and shows measurable reductions in peak water depth and flooded road percentage when drainage upgrades are enabled.

### 4. Known Limitations
- **Synthetic/Relative Elevation Relief:** Without survey-grade campus elevation data, flood depths represent relative waterlogging risk zones rather than calibrated absolute water levels.
- **Subsurface Drainage Abstraction:** Existing underground stormwater pipes and culvert capacities are not mapped in OpenStreetMap and are represented only through parameterized drainage sinks.
- **Single-Zone Scope:** Initial modeling is scoped to the Kasturba Bhawan corridor and does not account for upstream runoff inflows from neighboring campus sectors.