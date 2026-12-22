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

## My implementation proposal: Road exposure under flood scenarios

### Problem
A flood map shows the area covered by a scenario, but a person looking at it still has to work out which roads are affected. A road that only touches the flood boundary should not be shown the same way as a road with most of its length inside the flooded area.

### Proposed contribution
I plan to build a map layer and a results table that show how much of each road segment overlaps a selected flood scenario. I will start with a small synthetic road network and two synthetic flood polygons. For each road, I will calculate the length inside the polygon in metres and divide it by the total road length to get the percentage exposed. For example, if 40 metres of a 100-metre road fall inside the polygon, the table will report 40 m and 40% exposure. Roads that only touch the boundary at one point will be marked separately and counted as 0 m of overlap.

### Implementation and validation
I will first test the overlap calculation on a simple map with known distances: one road fully outside the polygon, one partly inside, one fully inside, and one touching only at the corner. I will compare the output against values calculated by hand. Once those tests pass, I will connect the calculation to the map and verify that both the road highlights and the table update when the scenario changes.

### Expected demo and limitations
The demo will switch between two flood scenarios and show which roads have newly become exposed and how their overlap lengths change. The results can help someone decide where to inspect first, but they do not confirm flooding, road closures, or safe travel. The first version will use clearly labelled synthetic data. Real road and flood datasets can be added later if the maintainers approve them.
