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

## Initial proposal — 3D campus flood digital twin

**Question for review.** Monsoon waterlogging can interrupt campus travel. For one IIT Roorkee road segment and its adjoining buildings and lawns, where might rainwater collect, and which drainage improvements could reduce flooded area within a fixed simulated budget?

### Select one zone

Screen a short stretch of Main Road alongside alternatives near MAC or a Bhawan. Ask the mentor to confirm waterlogging evidence from dated, shareable observations. Prefer a site with continuous map coverage, usable ground elevations and a boundary that captures local runoff paths. Agree on one boundary and document any flows it excludes before modelling. These are candidates only.

### Build the scene from traceable inputs

- Query OpenStreetMap via Overpass for building footprints, roads and mapped lawns. Check gaps against approved campus mapping. Display [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), follow ODbL obligations and retain other providers' required credits.
- Use the [dataset manifest](data/manifests/dataset-template.yml) to record custodian, URL, version, acquisition and access dates, licence, coverage, resolution, CRS, vertical datum, units, missing values, transformations and limitations. Keep raw, large, restricted and sensitive inputs out of Git. Publish only cleared derivatives.
- Use repeatable offline GDAL scripts to check geometry, clip layers and project WGS 84 GeoJSON into local metres (proposed UTM zone 44N, EPSG:32644). Align elevations to one grid and subtract a shared origin for rendering. Preserve the inverse transform.
- Prefer approved ground surveys or a fine-resolution terrain model. Check whether it resolves depressions and raised roads. If only coarse elevation is available, label any added relief as illustrative and test its influence. Extrude footprints using documented heights or clearly marked defaults. Drape roads and lawns over the terrain.

### Compare drainage options

Use React and Vite for controls and a static build, with Three.js for terrain, buildings and orbit, pan and zoom. Keep heavy processing offline. Run a small, separately tested JavaScript grid model in a web worker so camera controls remain responsive.

At each time step, convert uniform rainfall (mm/h) to water volume over each exposed cell. Subtract infiltration and drainage up to available water, then move a bounded share downslope to neighbours with lower water surfaces (ground elevation plus depth). Track storage, losses and boundary discharge. Document assumptions for roof runoff, outlets, infiltration and transfer rates. This simplified surface model omits pipe hydraulics and cannot provide operational forecasts.

Let users vary rainfall from light to heavy monsoon, set duration and toggle extra storm drains or permeable pavement. Drains increase local removal capacity and pavement increases infiltration. Assign illustrative costs per drain and per square metre, show spending against the cap and block over-budget combinations. Compare each option with the same storm and terrain without upgrades.

Highlight affected roads and colour cells by simulated depth. Show the percentage of modelled outdoor area above a visible depth threshold at the same elapsed time in both runs. Label sourced features, assumed parameters, illustrative geometry and simulated results separately.

### Four-week plan and checks

1. **Week 1** — Confirm scope, permissions and methods with the mentor, record decisions, acquire inputs and check the initial layout against reference landmarks.
2. **Week 2** — Build the 3D scene and verify scale, terrain alignment and camera controls.
3. **Week 3** — Implement rainfall and upgrades. Test dry conditions, pooling in a synthetic basin, water balance, non-negative depths, budget limits and repeatable comparisons.
4. **Week 4** — Finish the dashboard and test browser performance and sensitivity to grid size, terrain and assumed capacities. Compare simulated extent with independent dated observations if matching storm inputs exist. Otherwise report field accuracy as unknown.

Subject to mentor approval of the stack, data rights, assumptions and hosting, deliver a GitHub Pages demo link, reproducible setup and methods, test results with limitations, and a two-minute video comparing drainage options.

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
