# Drainage optimization contracts

PR #2 provides the installable `floodtwin_drainage` Python package, version `1.0` input and output Pydantic contracts, cross-field validators, structural `Protocol` interfaces, and three deterministic synthetic fixtures. Package version `1.0.0` describes this software release. Validating a case or result does not run a hydraulic model.

## Scope and ownership

This module's intended scope is budget-constrained drainage placement, synchronized baseline and intervention comparisons, a configurable hydraulic and drainage-sink adapter, and deterministic verification and capacity sensitivity. PR #2 establishes contracts for that work.

- `#11` supplies terrain, land-cover data and masks. GIS, DEM, LiDAR and Sentinel preprocessing and coordinate reprojection are outside this module.
- `#6` owns campus-scale runoff and hydraulic physics. This module defines interfaces for an adapter and does not implement a competing campus-scale surface-runoff engine.
- This module owns the proposed drainage catalog, scenario orchestration, cost constraints, optimization and verification interfaces.
- `#10` consumes documented outputs for visualization and owns frontend, Three.js and 3D rendering.

The planned synthetic storage proxy is a verification harness with prescribed synthetic transfers. It does not derive campus routing from terrain or make calibrated predictions.

## Installation and current Python API

From the repository root, using Python 3.11 or later, install the package and test dependencies.

```bash
python -m pip install -e "./flood-modelling/drainage[test]"
```

The exported PR #2 API provides `load_case`, `DrainageCaseV1`, `DrainageRunV1`, `canonical_case_sha256`, `affine_cell_area_m2`, `affine_cell_center` and `mm_per_hr_to_m_per_s`. Other models and structural interfaces are available in `floodtwin_drainage.contracts` and `floodtwin_drainage.protocols`.

```python
from floodtwin_drainage import (
    DrainageCaseV1,
    DrainageRunV1,
    affine_cell_area_m2,
    affine_cell_center,
    canonical_case_sha256,
    load_case,
    mm_per_hr_to_m_per_s,
)

case = load_case("tests/drainage/fixtures/single_cell_closed.json")
case_digest = canonical_case_sha256(case)
area_m2 = affine_cell_area_m2(case.grid.affine)
center_x_m, center_y_m = affine_cell_center(case.grid.affine, row=0, col=0)
rain_m_per_s = mm_per_hr_to_m_per_s(36)
```

`DrainageCaseV1` and `DrainageRunV1` validate the input and result schemas. The latter can validate a supplied result, but this package cannot yet generate a result. The digest uses a revalidated canonical representation and normalizes specified set-like collections. It is an input identity, not a scientific validity certificate.

## Version 1.0 contracts and geometry

`DrainageCaseV1` holds grid and land-cover metadata, scenario forcing and initial conditions, drain catalog, solver configuration, optimization settings, sensitivity settings and assumptions. `DrainageRunV1` describes a manifest, shared grid and reporting clock, baseline and with-drains results, comparison, cost ledger, mass-balance ledgers and sensitivity results. The manifest records geometry, boundary conditions, model family and version, parameter and roughness assumptions, scenarios, numerical settings, calibration and validation status, and uncertainty.

Quantities use SI units, including metres, square metres, cubic metres, m/s and m³/s. Serialized event times are integer milliseconds. Rainfall rates in mm/h can be converted to m/s by dividing by 3,600,000. Budgets and illustrative costs are exact integer **paise**. One INR equals 100 paise, so `100000` paise is ₹1,000.00. Integer arithmetic avoids currency rounding drift.

Rasters are flat, zero-based row-major arrays. A cell index is `row * cols + col`. Active cells require finite values in the relevant raster fields. Inactive cells use JSON `null` for elevation, land cover, permeable and evaluation fractions, initial depth and raster rainfall. The active mask must contain at least one active cell and the evaluated area must be positive. The validators reject unknown fields, duplicate JSON keys, nonfinite values and invalid types, including booleans for integers.

The affine origin is the corner of cell `(0, 0)`. Column and row vectors are expressed in metres and may describe rectangular or rotated grids. Cell area is the absolute determinant `abs(col_dx_m * row_dy_m - row_dx_m * col_dy_m)`, which must be finite and positive. A cell center adds `(col + 0.5)` column vectors and `(row + 0.5)` row vectors to the origin. Metadata declares a projected or local metric CRS, `xy` axis order and vertical datum. Validation rejects malformed declarations and recognizable geographic CRS references, but it does not resolve arbitrary CRS identifiers or perform reprojection. The upstream producer must supply and verify the metric CRS and alignment.

## Model assumptions and boundaries

The supplied fixtures identify the model family as **Synthetic discrete storage and prescribed transfer**, `synthetic_storage_v1` version `1.0.0`. This is a parameter contract only in PR #2. Roughness is not applicable to this proxy. Its fixture parameters, geometry, forcing and costs are synthetic or illustrative. The proxy is uncalibrated and has zero observational validation datasets.

The contracts describe closed boundaries or explicit outlets on active exterior faces. Faces touching active neighbors and internal NoData holes cannot be outlets. Proxy transfer endpoints must be distinct active cells, directed links must be unique, and configured outlet-rate IDs must match declared outlets. The configured maximum step must satisfy the proxy's prescribed-transfer positivity condition. This validation does not establish stability for a future `#6` solver.

Infiltration is either disabled or specified as a nonnegative constant capacity for each active land-cover class, with a nonnegative multiplier and per-cell permeable fraction. These are screening assumptions. The v1 drain behavior is `external_capacity_sink`. Each drain specifies its total volumetric capacity in m³/s and a weighted footprint. The planned proxy distributes capacity in proportion to the positive integer footprint weights and does not redistribute unused capacity from dry footprint cells. The validator rejects overlapping footprints with existing drains and establishes symmetric conflicts for overlapping candidate footprints. Actual withdrawal and routing are not implemented in PR #2.

## Accounting, comparison and sensitivity contracts

The required five-term water balance is

```text
Rainfall P = ΔStorage + Infiltration I + Drainage D + Boundary_Outflow O
```

All terms are volumes in m³. `ΔStorage` is final minus initial storage and may be negative. Internal transfers are not external outflow. Output contracts represent interval and cumulative ledger rows, residuals, tolerances, per-drain and per-outlet volumes, and pass flags. PR #2 validates declared ledger relationships; stepwise hydraulic mass-balance enforcement belongs to the planned solver and scenario work.

The planned comparison uses the same grid, initial conditions, forcing, boundary, solver and reporting clock for baseline and with-drains scenarios, with existing drains active in both. The output contract checks relevant shared metadata and synchronized frames. For future metric calculations, flooded area uses the strict threshold `h_i > h_*` with the evaluation-area fraction as a weight. With a positive evaluated area, `flooded_area_m2 > 0` and `excess_volume_m3 > 0` agree when both use the same cells and weights. Metric calculation is not implemented in PR #2.

The sensitivity contract requires capacity multipliers 0.5, 1.0 and 1.5, with selected interventions fixed and existing drainage unchanged. The bounds are the minimum, nominal and maximum of the evaluated cases. PR #2 validates the structure and relationships of supplied sensitivity results; it does not execute sensitivity runs. Bounds are scenario results, not statistical confidence intervals.

Numerical settings are case inputs, including maximum step, reporting times, mass tolerances and depth tolerance. The three fixtures use `float64`, absolute mass tolerance `1e-9` m³, relative mass tolerance `1e-10` and depth tolerance `1e-12` m. These are illustrative fixture settings, not established tolerances for an external or campus-scale solver. The proposed future closure check is `abs(R) <= abs_tol + rel_tol * max(P, abs(ΔStorage) + I + D + O)`. External adapter tolerances and stability require separate verification.

## Roadmap and integration

PR #3 is planned to implement the standalone proxy execution, drainage sink, hydraulic adapter, mass-balance verification and synchronized scenario comparison. PR #4 is planned to implement the budget optimizer, sensitivity runner and CLI. **`python -m floodtwin_drainage ...` is not implemented in PR #2.**

Before integration, agree with `#11` on raster ordering, masks, land-cover identifiers, affine geometry and metric CRS. Agree with `#6` on solver stepping, sink coupling, initial and other storage, boundary exchanges and flux accounting. Agree with `#10` on output transport, raster size and visualization needs. External solver parameter schemas must be registered by trusted Python adapters. JSON does not specify executable class paths.

For fixture calculations, verification commands and the scope of each test, see [the drainage test README](../../tests/drainage/README.md).

## Disclaimers

The following wording is taken verbatim from `ILLUSTRATIVE_DISCLAIMER` and `SYNTHETIC_DISCLAIMER` in `contracts.py`.

> These results are illustrative scenario comparisons using assumed drainage capacities and costs. Capacity sensitivity represents the response to specified parameter changes. It is not a statistical confidence interval, a calibrated campus flood prediction, an engineering construction recommendation, or an official flood warning.
>
> All hydraulic transfers and fixtures are synthetic.
