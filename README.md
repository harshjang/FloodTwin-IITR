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

## Proposed Contribution: Geospatial Preprocessing and Terrain Analysis Pipeline — divyansh1729

### Problem

Downstream flood analysis and 3D visualisation require consistent, validated terrain and geographical datasets. This contribution aims to build a reusable pipeline that prepares these datasets and derives basic terrain-based hydrological indicators for FloodTwin IITR.

Its outputs will be made available to other contributors working on the 3D campus twin and road-exposure analysis.

### Proposed Scope

**1. Data Ingestion and Validation**
- Load DEM rasters and vector datasets containing buildings, roads and study-area boundaries.
- Validate geometries, raster dimensions, NoData values, spatial coverage and required metadata.
- Record dataset provenance, licences and processing assumptions.

**2. Geospatial Preprocessing**
- Use EPSG:32643 (WGS 84 / UTM zone 43N) as the proposed working CRS, subject to study-area verification.
- Reproject and clip vector and raster datasets to an approved campus study area.
- Preserve building and road features as vector layers.
- Target a 1–5 m DEM resolution where suitable approved data is available; document the actual source resolution.
- Align all derived terrain rasters to a common grid.
- Generate rasterised building and road masks aligned to the same grid.
- Preserve and document vertical datum information without assuming an unverified vertical transformation.

**3. Terrain Analysis**
- Implement configurable DEM sink filling, with documented treatment of genuine terrain depressions.
- Derive flow direction and flow accumulation using a documented terrain-analysis method.
- Generate a configurable low-lying terrain hotspot layer.
- Document the algorithms, parameters, units and limitations of each output.

**4. Configuration and Execution**
- Provide a YAML configuration for input datasets, study-area boundary, CRS, processing parameters and output paths.
- Develop a command-line interface (CLI) to execute the pipeline.
- Keep individual processing stages modular and reusable.

### Proposed Outputs

- GeoPackage (`.gpkg`) containing processed building, road and boundary layers.
- GeoTIFF (`.tif`) containing the prepared DEM, sink-filled DEM, flow direction, flow accumulation, low-lying hotspot rasters, and rasterised building and road masks.
- JSON metadata and validation reports recording data provenance, CRS, resolution, units, processing parameters and software versions.

All derived terrain rasters and masks will share a consistent grid definition, including CRS, resolution, dimensions, origin and alignment. NoData conventions and output schemas will be documented.

### Data Assumptions

- The study area and authoritative elevation source will be confirmed with the maintainers.
- Synthetic raster and vector datasets will be used during initial development and testing.
- Real datasets will only be used after approval and verification of their access and redistribution licences.
- OpenStreetMap data, if used, will be attributed appropriately under its ODbL licence.
- The actual DEM resolution, vertical reference and limitations will be recorded rather than assumed.

### Validation and Testing

- Use synthetic raster and vector fixtures with known expected results.
- Test CRS transformation, clipping, geometry validation, raster alignment and NoData handling.
- Verify sink filling, flow direction and flow accumulation using small hand-checkable elevation grids.
- Compare flow accumulation results against a reference terrain-analysis library on the same test grid.
- Test reproducibility by running the same configuration repeatedly.
- Validate output formats, metadata and grid consistency.
- Automate tests using pytest and GitHub Actions.

### Implementation Timeline

**Week 1:** Repository review, data-source assessment, Python environment, data ingestion and validation.

**Week 2:** CRS handling, vector preprocessing, DEM clipping, raster alignment and standardised outputs.

**Week 3:** Sink filling, flow direction, flow accumulation, hotspot analysis and synthetic tests.

**Week 4:** YAML configuration, CLI, reproducibility metadata, CI, documentation and a minimal end-to-end demo displaying processed outputs and the hotspot layer on a simple map (demonstration only, not the production frontend).

**Optional extension (time permitting):** Perform a sensitivity check to examine how hotspot identification changes with different sink-filling parameters or DEM resolutions.

### Risks

DEM availability (fallback: synthetic data), potential overlap with other contributors' workstreams, and terrain-analysis library installation or compatibility issues on Windows.

### Limitations and Out of Scope

This contribution focuses on geospatial preprocessing and terrain-derived indicators. It does not independently provide validated flood predictions, flood-depth modelling, drainage simulation, a complete hydrological model or the production 3D frontend.

Terrain-derived flow and hotspot outputs will be treated as analytical indicators, with their assumptions and limitations clearly documented.

### Open Questions for Maintainers

- Which campus study area should be used?
- Which elevation dataset and resolution are approved?
- What vertical reference and raster grid conventions should be followed?
- Which terrain-flow algorithm and validation criteria should be adopted?
- Are there existing processing interfaces or output conventions that this module must follow?
- How should rasterised building and road masks be encoded for downstream simulation and analysis?