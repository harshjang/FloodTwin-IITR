# Drainage contract verification

PR #2 tests the installable package's version `1.0` contracts, validators, serialization, helper functions and three small deterministic synthetic fixtures. The suite performs **software verification** of the stated checks. It does not execute a hydraulic solver, calculate scenario comparisons, optimize drainage or run capacity sensitivity.

**Physical or observational validation is not claimed.** The synthetic proxy is a contract for future work, is uncalibrated and has zero observational validation datasets. Passing these tests does not establish that modeled water levels or drainage performance match campus observations. Do not commit real, large or restricted datasets as fixtures.

From the repository root, after installing the package with its test extra, run the PR #2 suite.

```bash
python -m pip install -e "./flood-modelling/drainage[test]"
python -m pytest tests/drainage -v
```

There are 17 named test functions, with parameterized cases producing additional pytest executions. Each test's docstring states what it proves and does not prove.

## Synthetic fixtures and analytical targets

The input calculations below can be checked directly from the JSON. The tables labeled **future targets** describe the blueprint's expected results for planned PR #3–#4 solver and optimizer work. PR #2 does not calculate or verify those outputs.

### `single_cell_closed.json`

One closed 2 m × 2 m cell has area 4 m², zero initial depth, 10 s of rainfall at 0.001 m/s, infiltration capacity 0.00025 m/s and permeable fraction 1. The candidate sink has capacity 0.001 m³/s and the flood threshold is 0.002 m. Reporting times are 0, 5 and 10 s. Rainfall input is `4 × 0.001 × 10 = 0.040 m³`; the potential infiltration under the blueprint's water-availability assumption is `4 × 0.00025 × 10 = 0.010 m³`.

**Future PR #3–#4 analytical targets** use trapezoidal integration at those reporting times. Volumes are m³ and objective values are m³·s.

| Scenario | Rainfall | Infiltration | Drainage | Final storage | Objective |
|---|---:|---:|---:|---:|---:|
| Baseline | 0.040 | 0.010 | 0.000 | 0.030 | 0.0900 |
| 0.5× capacity | 0.040 | 0.010 | 0.005 | 0.025 | 0.0650 |
| 1.0× capacity | 0.040 | 0.010 | 0.010 | 0.020 | 0.0400 |
| 1.5× capacity | 0.040 | 0.010 | 0.015 | 0.015 | 0.0175 |

### `two_cell_transfer.json`

Two active cells each have area 1 m² and initial depths `[0.08, 0.00]` m, giving initial storage `1 × 0.08 + 1 × 0 = 0.080 m³`. Rainfall and infiltration are zero. The prescribed transfer from cell 0 to cell 1 is 0.5 s⁻¹ and the explicit outlet at cell 1 has rate 0.25 s⁻¹. The proposed step is 1 s and the duration is 2 s.

**Future PR #3 analytical targets** assume simultaneous transfers from the pre-transfer snapshot. All storage and outflow values are m³.

| Time (s) | Cell 0 | Cell 1 | Cumulative outflow | Total storage |
|---:|---:|---:|---:|---:|
| 0 | 0.080 | 0.000 | 0.000 | 0.080 |
| 1 | 0.040 | 0.040 | 0.000 | 0.080 |
| 2 | 0.020 | 0.050 | 0.010 | 0.070 |

The future final balance is `0 = (0.070 - 0.080) + 0 + 0 + 0.010` m³. It includes the signed initial-to-final storage change.

### `budget_conflict.json`

A 2 × 2 grid has three active 1 m² cells and one inactive cell. Zero initial storage and 1 s of rain at 0.020 m/s give rainfall `3 × 1 × 0.020 × 1 = 0.060 m³`. Infiltration is disabled, the boundary is closed and the depth threshold is 0.004 m. The budget is `100000` paise, or ₹1,000.00.

| Candidate | Cell | Capacity (m³/s) | Cost (paise) |
|---|---:|---:|---:|
| A | 0 | 0.012 | 60000 |
| B | 1 | 0.009 | 50000 |
| C | 2 | 0.009 | 50000 |

The budget-feasible subsets are the empty set, A, B, C and B + C. The fixture has no overlapping candidates; the overlap test derives its own input variation.

**Future PR #3–#4 analytical targets** for integrated excess volume use the reporting times 0 and 1 s.

| Selection | Cost (paise) | Objective (m³·s) |
|---|---:|---:|
| Empty | 0 | 0.0240 |
| A | 60000 | 0.0180 |
| B | 50000 | 0.0195 |
| C | 50000 | 0.0195 |
| B + C | 100000 | 0.0150 |

The planned exact-search target is B + C. In this example, the blueprint's greedy-only passes select A. PR #2 checks the fixture's costs and feasible subsets, not either optimizer result.

## PR #2 verification matrix

The rows below reproduce the scope stated in the implemented test docstrings.

| ID | Test function | What it proves | What it does not prove |
|---|---|---|---|
| C01 | `test_valid_case_roundtrip` | strict input/output serialization, stable hashing and registered schemas. | hydraulic correctness or compatibility with a future real solver. |
| C02 | `test_reject_invalid_dimensions` | dimensions must be strictly positive integers. | quality of a real input raster. |
| C03 | `test_reject_shape_mismatch` | row-major raster lengths must equal rows times columns. | alignment with surveyed geographic features. |
| C04 | `test_affine_area_and_centers` | affine area and cell-center math honors rectangular/rotated vectors. | CRS transformation accuracy. |
| C05 | `test_reject_invalid_crs` | malformed declarations and recognizable angular CRS references fail. | arbitrary CRS identifiers resolve to a metric projected CRS. |
| C06 | `test_nodata_mask_consistency` | active data, evaluation area and inactive nulls follow contract rules. | correctness of the upstream mask. |
| C07 | `test_reject_nonfinite_values` | nonfinite numeric input fails both Python and JSON loading. | a solver remains numerically stable. |
| C08 | `test_land_cover_infiltration_mapping` | enabled infiltration maps every active land-cover class to a valid capacity. | calibration or physical realism of soil-infiltration rates. |
| C09 | `test_rainfall_units_and_intervals` | SI conversion and complete, contiguous, spatially typed forcing. | realism or temporal accuracy of observed rainfall. |
| C10 | `test_reject_invalid_candidate` | candidate IDs, cost, capacity, footprint and eligibility are validated. | physical or construction feasibility of a candidate. |
| C11 | `test_overlap_conflict_detection` | overlapping/conflicting proposals create symmetric exclusion pairs. | hydraulic interactions between real assets. |
| C12 | `test_budget_integer_validation` | malformed budgets fail and output cost ledgers use exact paise. | the accuracy of illustrative monetary estimates. |
| C13 | `test_reject_invalid_boundary` | outlets use unique active exterior faces and matching proxy outlet IDs. | real discharge outlet locations or hydraulic boundary behavior. |
| C14 | `test_reject_invalid_numerics` | invalid clocks, tolerances, proxy transfer limits and search/sensitivity settings fail. | numerical convergence or physical hydraulic stability. |
| C15 | `test_fixture_single_cell_inputs` | fixture A matches the blueprint's analytical geometry and forcing. | simulated water depths, mass closure or capacity sensitivity. |
| C16 | `test_fixture_transfer_inputs` | fixture B contains the required initial storage, links and outlet. | actual transfer execution or routing realism. |
| C17 | `test_fixture_budget_inputs` | fixture C has the intended mask, exact costs and feasible subsets. | implemented optimizer correctness or hydraulic effectiveness. |
