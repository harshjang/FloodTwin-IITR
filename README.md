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


## Initial implementation proposal: 3D rainfall waterlogging twin for Kasturba Bhawan

### Problem and study area

Rainfall can cause localized waterlogging that disrupts movement around Kasturba Bhawan and the nearby hockey ground at IIT Roorkee. This project will create an interactive digital twin of that campus zone to show where rainwater may collect and help users compare possible drainage improvements. The study area includes the buildings, roads, paved surfaces, grounds, vegetation, and visible drainage features in the zone, approximately 29°52′ N, 77°54′ E.

### Approach and tools

Over four weeks, the project will build a browser-based 3D map using React and Three.js. OpenStreetMap data exported through Overpass Turbo will provide initial roads and building footprints; an appropriate elevation source will provide terrain. Campus map information and field observations can refine surface and drainage features. Data sources, dates, licences, resolution, coordinate systems, units, and processing steps will be recorded.

A simple grid-based model will show relative water accumulation as users adjust rainfall intensity. Two or three selectable interventions, such as additional storm drains or permeable paving, will let users compare simulated outcomes and illustrative costs. The interface will include a scenario dashboard and navigable 3D scene.

### Plan and checks

- **Week 1:** Confirm the compact study boundary; obtain and prepare map data. Milestone: load the campus footprints in the 3D project.
- **Week 2:** Add buildings, roads, open spaces, terrain variation, and camera controls. Milestone: navigable 3D campus scene.
- **Week 3:** Add rainfall controls, grid-based accumulation, and drainage options. Milestone: compare rainfall and intervention scenarios.
- **Week 4:** Refine the dashboard, deploy the web demo or package an executable, and record a two-minute walkthrough.

During development, map features will be checked against campus imagery and available ground information. Scenario behavior will be reviewed across rainfall settings and terrain conditions, and available campus observations or event records can guide refinements. Assumptions and illustrative intervention costs will be documented alongside the results.

### Expected output

An interactive 3D digital twin of the Kasturba Bhawan and hockey ground zone with a rainfall intensity control, visual water accumulation, two or three drainage comparison options, a dashboard, and a shareable demonstration. The simulation supports scenario exploration; detailed drainage design would use surveyed infrastructure and engineering calculations.
