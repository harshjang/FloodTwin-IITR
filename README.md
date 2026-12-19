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



## Proposed Contribution: Geospatial Data Validation and Preprocessing Workflow

### 1. Problem Statement

Geospatial datasets are essential inputs for flood analysis. However, inconsistencies in coordinate reference systems (CRS), raster resolution, no-data values, vector geometries, and dataset metadata can affect the reliability of downstream geospatial and flood-modelling workflows.

This contribution proposes a reusable workflow to inspect and validate geospatial datasets before they are used in further analysis.

### 2. Proposed Approach

The implementation will focus on:

- Inspecting raster and vector datasets and extracting their metadata.
- Recording CRS metadata and reporting when it is missing. CRS compatibility,
  suitability, equivalence, and cross-dataset comparison are outside the current
  validation component.
- Validating raster resolution, dimensions, data types, and no-data values.
- Checking vector geometries for invalid or empty features.
- Verifying the availability of essential dataset metadata and provenance information.
- Generating a structured validation report highlighting errors, warnings, and missing information.

### 3. Proposed Tools and Technologies

- Python standard library for shared reports, manifest checks, and `unittest` tests.
- Rasterio for read-only raster metadata inspection.
- Fiona and Shapely (optional) for read-only vector inspection and geometry validity.

GeoPandas and PyProj were initial candidates but are not dependencies of the
current validation component. The component does not transform CRS or preprocess
datasets. Maintainers should confirm dependency and integration choices during
review; future processing tools remain subject to project requirements and
mentor approval.

### 4. Data Requirements

The workflow will use approved sample raster and vector datasets with documented sources, licences, spatial coverage, CRS, units, and resolution.

No restricted or unapproved datasets will be committed to the repository.

### 5. Validation Plan

The workflow will be tested using representative raster and vector datasets, including cases with:

- Valid and missing CRS information.
- Different raster resolutions.
- Missing or inconsistent no-data values.
- Valid and invalid vector geometries.
- Complete and incomplete dataset metadata.

Expected validation results will be checked against known dataset properties and controlled test cases.

### 6. Expected Deliverables

- Reusable geospatial dataset inspection and validation scripts.
- CRS, raster metadata, and vector geometry validation checks.
- Structured validation reports.
- Documentation explaining the workflow, assumptions, limitations, and usage.

### 7. Scope and Dependencies

This is an initial implementation proposal. The study area, approved datasets, final validation requirements, and technology choices will be confirmed with the project mentor before implementation.
