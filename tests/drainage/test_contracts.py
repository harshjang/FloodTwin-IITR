"""PR #2 verification matrix C01–C14: wire contracts only."""

from copy import deepcopy
import json

from pydantic import Field, ValidationError
import pytest

from floodtwin_drainage import (
    DrainageCaseV1, DrainageRunV1, affine_cell_area_m2, affine_cell_center,
    canonical_case_sha256, load_case, mm_per_hr_to_m_per_s,
)
from floodtwin_drainage.contracts import (
    AffineV1, ContractModel, CrsV1, GridMetadataV1, OptimizationResultV1,
    ILLUSTRATIVE_DISCLAIMER, SYNTHETIC_DISCLAIMER,
    SolverParametersV1, SyntheticStorageParamsV1, register_solver_parameters,
)
from floodtwin_drainage.protocols import HydraulicSolver, ScenarioEvaluator


def _replace(data: dict, path: tuple, value: object) -> None:
    node = data
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value


def _dry_run_payload(single_data: dict) -> dict:
    """A hand-authored dry result for schema round-trip, with no solver execution."""
    case = deepcopy(single_data)
    case["scenario"]["rainfall"]["intervals"][0]["rate_m_per_s"] = 0.0
    validated = DrainageCaseV1.model_validate(case)
    grid = {
        key: case["grid"][key] for key in GridMetadataV1.model_fields
    }
    times = case["scenario"]["numerics"]["report_times_ms"]
    span = case["scenario"]["duration_ms"]
    allowed = case["scenario"]["numerics"]["mass_abs_tol_m3"]

    def mass_row(start: int, end: int) -> dict:
        return dict(
            start_ms=start, end_ms=end, rainfall_m3=0.0, delta_storage_m3=0.0,
            infiltration_m3=0.0, drainage_m3=0.0, boundary_outflow_m3=0.0,
            residual_m3=0.0, allowed_residual_m3=allowed, passed=True,
            drainage_by_id_m3={}, outflow_by_id_m3={},
        )

    ledger = dict(
        initial_storage_m3=0.0, final_storage_m3=0.0,
        intervals=[mass_row(a, b) for a, b in zip(times, times[1:])],
        cumulative=mass_row(0, span), max_native_step_abs_residual_m3=0.0,
        max_cumulative_abs_residual_m3=0.0, all_checks_passed=True,
    )
    definition = dict(active_existing_ids=[], selected_candidate_ids=[], capacity_multiplier=1.0)
    summary = dict(
        objective_m3_s=0.0, peak_flooded_area_m2=0.0, peak_flooded_fraction=0.0,
        peak_depth_m=0.0, peak_storage_m3=0.0, final_storage_m3=0.0,
        time_of_peak_depth_ms=0,
    )
    frames = [
        dict(time_ms=t, depth_m=[0.0], storage_m3=0.0, evaluated_area_m2=4.0,
             flooded_area_m2=0.0, flooded_fraction=0.0, max_depth_m=0.0,
             excess_volume_m3=0.0)
        for t in times
    ]
    result = dict(
        **definition, frames=frames, ledger=ledger, summary=summary,
        numerical_diagnostics=dict(native_step_count=2, corrected_depth_count=0,
                                   roundoff_correction_m3=0.0, warnings=[]),
    )
    config, scenario = case["solver"], case["scenario"]
    manifest = dict(
        case_id=case["case_id"], case_sha256=canonical_case_sha256(validated),
        module_version="1.0.0", source_revision=None, python_version="3.11",
        dependency_versions={}, model_family=config["model_family"],
        model_version=config["model_version"], solver_id=config["solver_id"],
        solver_parameters=config["parameters"], geometry=grid,
        boundary_conditions=scenario["boundary"], rainfall=scenario["rainfall"],
        infiltration=scenario["infiltration"], initial_conditions=scenario["initial_depth_m"],
        numerical_settings=scenario["numerics"], optimization_settings=case["optimization"],
        sensitivity_settings=case["sensitivity"],
        scenario_definitions=dict(
            scenario_id=scenario["scenario_id"], duration_ms=span,
            flood_threshold_m=scenario["flood_threshold_m"],
            baseline=definition, with_drains=definition,
        ),
        catalog_snapshot=case["catalog"], assumptions=case["assumptions"],
        roughness_assumptions="Not applicable", calibration_status="Uncalibrated",
        validation_status="Synthetic verification only", validation_datasets=[],
        uncertainty_notes=case["uncertainty_notes"],
        synthetic=True, illustrative=True, official_warning=False,
    )
    metrics = dict(objective_m3_s=0.0, objective_reduction_m3_s=0.0,
                   peak_depth_m=0.0, peak_flooded_area_m2=0.0,
                   final_storage_m3=0.0, drainage_m3=0.0)
    multipliers = case["sensitivity"]["capacity_multipliers"]
    budget = case["optimization"]["budget_paise"]
    return deepcopy(dict(
        schema_version="1.0", run_id="dry_run", manifest=manifest, grid=grid, time_ms=times,
        baseline=dict(scenario_name="baseline", **result),
        with_drains=dict(scenario_name="with_drains", **result),
        comparison=dict(
            depth_reduction_m=[[0.0] for _ in times],
            flooded_area_reduction_m2=[0.0 for _ in times],
            storage_reduction_m3=[0.0 for _ in times],
            excess_volume_reduction_m3=[0.0 for _ in times],
            peak_depth_reduction_m=0.0, peak_flooded_area_reduction_m2=0.0,
            objective_reduction_m3_s=0.0, objective_reduction_fraction=None,
        ),
        optimization=dict(
            algorithm="exact_enumeration", optimality_proven=True,
            termination_reason="enumerated", evaluations=2, cache_hits=0,
            selected_ids=[], selected_drains=[], budget_paise=budget,
            total_cost_paise=0, remaining_budget_paise=budget,
            baseline_objective_m3_s=0.0, selected_objective_m3_s=0.0,
            objective_reduction_m3_s=0.0, objective_reduction_fraction=None,
        ),
        sensitivity=dict(
            selected_ids=[], multipliers=multipliers, selection_fixed=True,
            cases=[dict(multiplier=m, **metrics, ledger=ledger, mass_balance_passed=True)
                   for m in multipliers],
            bounds={name: dict(minimum=0.0, nominal=0.0, maximum=0.0) for name in metrics},
        ),
        disclaimer=f"{ILLUSTRATIVE_DISCLAIMER} {SYNTHETIC_DISCLAIMER}",
    ))


@pytest.mark.parametrize("fixture_name", ["single_cell_closed", "two_cell_transfer", "budget_conflict"])
def test_valid_case_roundtrip(fixture_dir, fixture_name, single_data, tmp_path):
    """Proves: strict input/output serialization, stable hashing and registered schemas.
    Does not prove: hydraulic correctness or compatibility with a future real solver.
    """
    case = load_case(fixture_dir / f"{fixture_name}.json")
    assert isinstance(case.solver.parameters, SyntheticStorageParamsV1)
    dumped = case.model_dump(mode="json")
    assert DrainageCaseV1.model_validate_json(case.model_dump_json()) == case
    schema = DrainageCaseV1.model_json_schema()
    assert schema["additionalProperties"] is False
    assert DrainageRunV1.model_json_schema()["additionalProperties"] is False
    assert len(canonical_case_sha256(case)) == 64
    reordered = deepcopy(dumped)
    reordered["catalog"]["candidates"].reverse()
    reordered["catalog"]["existing"].reverse()
    reordered["solver"]["parameters"]["transfers"].reverse()
    reordered["sensitivity"]["capacity_multipliers"].reverse()
    reordered["scenario"]["boundary"]["outlets"].reverse()
    assert canonical_case_sha256(DrainageCaseV1.model_validate(reordered)) == canonical_case_sha256(case)
    reordered["optimization"]["budget_paise"] += 1
    assert canonical_case_sha256(DrainageCaseV1.model_validate(reordered)) != canonical_case_sha256(case)

    for path, value in [(("unexpected",), 0), (("grid", "extra"), 0),
                        (("solver", "parameters", "extra"), 0),
                        (("solver", "solver_id"), "unregistered")]:
        bad = deepcopy(dumped)
        _replace(bad, path, value)
        with pytest.raises(ValidationError):
            DrainageCaseV1.model_validate(bad)
    duplicate = tmp_path / "duplicate.json"
    duplicate.write_text('{"schema_version":"1.0","schema_version":"1.0"}')
    with pytest.raises(ValueError, match="duplicate JSON key"):
        load_case(duplicate)

    run_data = _dry_run_payload(single_data)
    run = DrainageRunV1.model_validate(run_data)
    assert DrainageRunV1.model_validate_json(run.model_dump_json()) == run
    for path, value in [
        (("time_ms", 1), 4000),
        (("baseline", "frames", 0, "depth_m"), [None]),
        (("optimization", "remaining_budget_paise"), 1),
        (("optimization", "objective_reduction_fraction"), 0.0),
        (("sensitivity", "bounds", "objective_m3_s", "maximum"), 1.0),
        (("manifest", "official_warning"), True),
        (("manifest", "official_warning"), 0),
        (("comparison", "extra"), "bad"),
        (("disclaimer",), "Unsupported prediction"),
        (("baseline", "ledger", "cumulative", "residual_m3"), 0.02),
        (("baseline", "ledger", "cumulative", "allowed_residual_m3"), 1.0),
    ]:
        invalid = deepcopy(run_data)
        _replace(invalid, path, value)
        with pytest.raises(ValidationError):
            DrainageRunV1.model_validate(invalid)
    assert all(name in ContractModel.model_config for name in (
        "extra", "strict", "allow_inf_nan", "protected_namespaces"
    ))
    assert HydraulicSolver.solve and ScenarioEvaluator.evaluate

    # The future adapter supplies a trusted strict schema, never an import path.
    # Register a single stable class once (each parametrized run has its own ID).
    class TestAdapterParams(SolverParametersV1):
        coefficient: float = Field(ge=0)

    solver_id = f"test_adapter_{fixture_name}"
    register_solver_parameters(solver_id, TestAdapterParams)
    external = deepcopy(dumped)
    external["source_kind"] = "external"
    external["solver"]["solver_id"] = solver_id
    external["solver"]["parameters"] = {"coefficient": 0.25}
    adapted = DrainageCaseV1.model_validate(external)
    assert isinstance(adapted.solver.parameters, TestAdapterParams)
    assert adapted.model_dump(mode="json")["solver"]["parameters"] == {"coefficient": 0.25}
    assert DrainageCaseV1.model_validate_json(adapted.model_dump_json()) == adapted


@pytest.mark.parametrize("field,value", [
    ("rows", 0), ("cols", -1), ("rows", True), ("cols", 1.5), ("rows", "2"),
])
def test_reject_invalid_dimensions(case_data, field, value):
    """Proves: dimensions must be strictly positive integers.
    Does not prove: quality of a real input raster.
    """
    case_data["grid"][field] = value
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(case_data)


@pytest.mark.parametrize("path", [
    ("grid", "active_mask"), ("grid", "evaluation_fraction"),
    ("grid", "elevation_m"), ("grid", "land_cover"),
    ("grid", "permeable_fraction"), ("grid", "drain_eligible_mask"),
    ("scenario", "initial_depth_m"),
])
def test_reject_shape_mismatch(case_data, path):
    """Proves: row-major raster lengths must equal rows times columns.
    Does not prove: alignment with surveyed geographic features.
    """
    parent = case_data[path[0]]
    parent[path[1]].pop()
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(case_data)


@pytest.mark.parametrize("col_vector,row_vector,expected_area,expected_center", [
    ((2.0, 0.0), (0.0, -3.0), 6.0, (13.0, 15.5)),
    ((0.0, 2.0), (3.0, 0.0), 6.0, (14.5, 23.0)),
    ((2.0, 1.0), (1.0, -3.0), 7.0, (14.5, 17.0)),
])
def test_affine_area_and_centers(col_vector, row_vector, expected_area, expected_center):
    """Proves: affine area and cell-center math honors rectangular/rotated vectors.
    Does not prove: CRS transformation accuracy.
    """
    affine = AffineV1(
        origin_x_m=10.0, origin_y_m=20.0,
        col_dx_m=col_vector[0], col_dy_m=col_vector[1],
        row_dx_m=row_vector[0], row_dy_m=row_vector[1],
    )
    assert affine_cell_area_m2(affine) == expected_area
    assert affine_cell_center(affine, 1, 1) == expected_center
    assert affine.cell_area_m2 == expected_area
    with pytest.raises(ValidationError):
        AffineV1.model_validate({**affine.model_dump(), "row_dx_m": col_vector[0],
                                 "row_dy_m": col_vector[1]})


@pytest.mark.parametrize("field,value", [
    ("kind", "geographic"), ("horizontal_unit", "degree"), ("horizontal_unit", "ft"),
    ("axis_order", "yx"),
    ("identifier", ""), ("identifier", "EPSG:4326"), ("identifier", "EPSG:4269"),
    ("identifier", "OGC:CRS84"), ("identifier", "GEOGCRS[WGS 84]"),
])
def test_reject_invalid_crs(case_data, field, value):
    """Proves: malformed declarations and recognizable angular CRS references fail.
    Does not prove: arbitrary CRS identifiers resolve to a metric projected CRS.
    """
    assert CrsV1(kind="projected_metric", identifier="EPSG:32643",
                 horizontal_unit="m", axis_order="xy")
    crs = case_data["grid"]["crs"]
    crs.update(kind="projected_metric", identifier="EPSG:32643")
    crs[field] = value
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(case_data)
    del crs[field]
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(case_data)


@pytest.mark.parametrize("path,value", [
    (("grid", "elevation_m", 3), 0.0), (("grid", "elevation_m", 0), None),
    (("grid", "land_cover", 3), "ground"), (("grid", "land_cover", 0), None),
    (("grid", "permeable_fraction", 3), 0.0),
    (("grid", "permeable_fraction", 0), None),
    (("grid", "permeable_fraction", 0), 1.1),
    (("grid", "evaluation_fraction", 3), 0.0),
    (("grid", "evaluation_fraction", 0), None),
    (("grid", "evaluation_fraction"), [0.0, 0.0, 0.0, None]),
    (("grid", "active_mask"), [False] * 4),
    (("grid", "drain_eligible_mask", 3), True),
    (("scenario", "initial_depth_m", 3), 0.0),
    (("scenario", "initial_depth_m", 0), None),
    (("scenario", "initial_depth_m", 0), -0.01),
    (("scenario", "rainfall", "intervals", 0, "rate_m_per_s"), [0.0, 0.0, 0.0, 0.0]),
    (("scenario", "rainfall", "intervals", 0, "rate_m_per_s"), [None, 0.0, 0.0, None]),
    (("scenario", "rainfall", "intervals", 0, "rate_m_per_s"), [0.0, 0.0, 0.0]),
])
def test_nodata_mask_consistency(case_data, path, value):
    """Proves: active data, evaluation area and inactive nulls follow contract rules.
    Does not prove: correctness of the upstream mask.
    """
    if "rainfall" in path:
        case_data["scenario"]["rainfall"]["mode"] = "raster"
        case_data["scenario"]["rainfall"]["intervals"][0]["rate_m_per_s"] = [0.0, 0.0, 0.0, None]
        DrainageCaseV1.model_validate(case_data)
    _replace(case_data, path, value)
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(case_data)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
@pytest.mark.parametrize("path", [
    ("grid", "elevation_m", 0), ("grid", "affine", "origin_x_m"),
    ("scenario", "rainfall", "intervals", 0, "rate_m_per_s"),
    ("scenario", "initial_depth_m", 0), ("catalog", "candidates", 0, "capacity_m3_per_s"),
    ("scenario", "numerics", "mass_rel_tol"),
])
def test_reject_nonfinite_values(case_data, path, value, tmp_path):
    """Proves: nonfinite numeric input fails both Python and JSON loading.
    Does not prove: a solver remains numerically stable.
    """
    _replace(case_data, path, value)
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(case_data)
    file = tmp_path / "nonfinite.json"
    file.write_text(json.dumps(case_data))
    with pytest.raises(ValueError, match="nonfinite"):
        load_case(file)


@pytest.mark.parametrize("mode,mapping,multiplier", [
    ("constant_capacity_by_cover", {}, 1.0),
    ("constant_capacity_by_cover", {"other": 0.0}, 1.0),
    ("constant_capacity_by_cover", {"synthetic_ground": -0.1}, 1.0),
    ("constant_capacity_by_cover", {"synthetic_ground": 0.1}, -1.0),
    ("disabled", {"synthetic_ground": 0.1}, 1.0),
])
def test_land_cover_infiltration_mapping(single_data, mode, mapping, multiplier):
    """Proves: enabled infiltration maps every active land-cover class to a valid capacity.
    Does not prove: calibration or physical realism of soil-infiltration rates.
    """
    assert DrainageCaseV1.model_validate(single_data).scenario.infiltration.capacity_m_per_s_by_cover
    single_data["scenario"]["infiltration"] = dict(
        mode=mode, capacity_m_per_s_by_cover=mapping, multiplier=multiplier
    )
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(single_data)


@pytest.mark.parametrize("intervals,mode", [
    ([(1, 1000, 0.0)], "uniform"),
    ([(0, 400, 0.1), (500, 1000, 0.0)], "uniform"),
    ([(0, 600, 0.1), (500, 1000, 0.0)], "uniform"),
    ([(500, 1000, 0.0), (0, 500, 0.1)], "uniform"),
    ([(0, 999, 0.1)], "uniform"),
    ([(0, 1001, 0.1)], "uniform"),
    ([(0, 0, 0.1), (0, 1000, 0.0)], "uniform"),
    ([(0, 1000, -0.1)], "uniform"),
    ([(0, 1000, True)], "uniform"),
    ([(0, 1000, 0.1)], "raster"),
    ([(0, 1000, [0.0, 0.0, 0.0, None])], "uniform"),
    ([], "uniform"),
])
def test_rainfall_units_and_intervals(case_data, intervals, mode):
    """Proves: SI conversion and complete, contiguous, spatially typed forcing.
    Does not prove: realism or temporal accuracy of observed rainfall.
    """
    assert mm_per_hr_to_m_per_s(36) == pytest.approx(1e-5)
    assert mm_per_hr_to_m_per_s(0) == 0
    for invalid in (-1, True, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            mm_per_hr_to_m_per_s(invalid)
    case_data["scenario"]["rainfall"]["intervals"] = [
        {"start_ms": 0, "end_ms": 500, "rate_m_per_s": 0.001},
        {"start_ms": 500, "end_ms": 1000, "rate_m_per_s": 0.0},
    ]
    DrainageCaseV1.model_validate(case_data)
    case_data["scenario"]["rainfall"] = {
        "mode": mode,
        "intervals": [dict(start_ms=a, end_ms=b, rate_m_per_s=r) for a, b, r in intervals],
    }
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(case_data)


@pytest.mark.parametrize("path,value", [
    (("catalog", "candidates", 0, "drain_id"), "B"),
    (("catalog", "candidates", 0, "drain_id"), "bad id"),
    (("catalog", "candidates", 0, "drain_id"), ""),
    (("catalog", "candidates", 0, "footprint"), []),
    (("catalog", "candidates", 0, "footprint", 0, "cell_index"), 3),
    (("catalog", "candidates", 0, "footprint", 0, "cell_index"), 4),
    (("catalog", "candidates", 0, "footprint", 0, "cell_index"), True),
    (("catalog", "candidates", 0, "footprint", 0, "weight"), 0),
    (("catalog", "candidates", 0, "footprint"), [
        {"cell_index": 0, "weight": 1}, {"cell_index": 0, "weight": 2}]),
    (("catalog", "candidates", 0, "capacity_m3_per_s"), 0.0),
    (("catalog", "candidates", 0, "cost_paise"), 0),
    (("catalog", "candidates", 0, "cost_paise"), 1.5),
    (("catalog", "candidates", 0, "cost_paise"), True),
    (("catalog", "candidates", 0, "behavior"), "retention"),
    (("grid", "drain_eligible_mask", 0), False),
    (("catalog", "candidates", 0, "conflicts_with"), ["A"]),
    (("catalog", "candidates", 0, "conflicts_with"), ["unknown"]),
])
def test_reject_invalid_candidate(case_data, path, value):
    """Proves: candidate IDs, cost, capacity, footprint and eligibility are validated.
    Does not prove: physical or construction feasibility of a candidate.
    """
    _replace(case_data, path, value)
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(case_data)


@pytest.mark.parametrize("mode", ["overlap", "explicit", "existing", "duplicate_existing"])
def test_overlap_conflict_detection(case_data, mode):
    """Proves: overlapping/conflicting proposals create symmetric exclusion pairs.
    Does not prove: hydraulic interactions between real assets.
    """
    catalog = case_data["catalog"]
    candidate_a, candidate_b, _ = catalog["candidates"]
    if mode == "overlap":
        candidate_b["footprint"][0]["cell_index"] = 0
    elif mode == "explicit":
        candidate_a["conflicts_with"] = ["B"]
    else:
        existing = {key: deepcopy(candidate_a[key]) for key in (
            "drain_id", "label", "behavior", "capacity_m3_per_s", "footprint"
        )}
        existing["drain_id"] = "existing_A" if mode == "existing" else "A"
        catalog["existing"] = [existing]
        with pytest.raises(ValidationError):
            DrainageCaseV1.model_validate(case_data)
        return
    validated = DrainageCaseV1.model_validate(case_data)
    assert validated.catalog.conflict_pairs == (("A", "B"),)
    assert validated.catalog.candidates[0].conflicts_with == ["B"]
    assert validated.catalog.candidates[1].conflicts_with == ["A"]
    assert validated.catalog.candidates[2].conflicts_with == []
    assert candidate_a["conflicts_with"] == (["B"] if mode == "explicit" else [])
    assert DrainageCaseV1.model_validate_json(validated.model_dump_json()) == validated


@pytest.mark.parametrize("value", [-1, 1.5, "100000", True, False])
def test_budget_integer_validation(case_data, value, single_data):
    """Proves: malformed budgets fail and output cost ledgers use exact paise.
    Does not prove: the accuracy of illustrative monetary estimates.
    """
    case_data["optimization"]["budget_paise"] = value
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(case_data)
    valid = _dry_run_payload(single_data)["optimization"]
    OptimizationResultV1.model_validate(valid)
    valid["total_cost_paise"] = 1
    with pytest.raises(ValidationError):
        OptimizationResultV1.model_validate(valid)


@pytest.mark.parametrize("mode", [
    "active_neighbor", "internal_hole", "outside_index", "inactive_outlet", "duplicate_face",
    "duplicate_id", "closed_with_outlet", "missing_id", "extra_id", "empty_open",
])
def test_reject_invalid_boundary(transfer_data, case_data, mode):
    """Proves: outlets use unique active exterior faces and matching proxy outlet IDs.
    Does not prove: real discharge outlet locations or hydraulic boundary behavior.
    """
    DrainageCaseV1.model_validate(transfer_data)
    data = transfer_data
    if mode in {"internal_hole", "inactive_outlet"}:
        data = case_data
        grid = data["grid"]
        if mode == "internal_hole":
            grid["rows"] = grid["cols"] = 3
            grid["active_mask"] = [True, True, True, True, False, True, True, True, True]
            grid["drain_eligible_mask"] = grid["active_mask"].copy()
            for field, value in (("elevation_m", 0.0), ("evaluation_fraction", 1.0),
                                 ("permeable_fraction", 1.0), ("land_cover", "ground")):
                grid[field] = [value if a else None for a in grid["active_mask"]]
            data["scenario"]["initial_depth_m"] = [0.0 if a else None for a in grid["active_mask"]]
            data["scenario"]["boundary"] = {
                "mode": "explicit_outlets",
                "outlets": [{"outlet_id": "X", "cell_index": 1, "face": "row_plus"}],
            }
        else:
            data["scenario"]["boundary"] = {
                "mode": "explicit_outlets",
                "outlets": [{"outlet_id": "X", "cell_index": 3, "face": "row_plus"}],
            }
        data["solver"]["parameters"]["outlet_rate_per_s"] = {"X": 0.1}
    else:
        boundary = data["scenario"]["boundary"]
        outlet = boundary["outlets"][0]
        params = data["solver"]["parameters"]
        if mode == "active_neighbor":
            outlet["face"] = "col_minus"
        elif mode == "outside_index":
            outlet["cell_index"] = 2
        elif mode == "duplicate_face":
            boundary["outlets"].append({**outlet, "outlet_id": "second"})
            params["outlet_rate_per_s"]["second"] = 0.1
        elif mode == "duplicate_id":
            boundary["outlets"].append({**outlet, "face": "row_plus"})
        elif mode == "closed_with_outlet":
            boundary["mode"] = "closed"
        elif mode == "missing_id":
            params["outlet_rate_per_s"] = {}
        elif mode == "extra_id":
            params["outlet_rate_per_s"]["extra"] = 0.1
        elif mode == "empty_open":
            boundary["outlets"] = []
            params["outlet_rate_per_s"] = {}
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(data)

    # Exterior-connected inactive cells are AOI exterior, unlike internal holes.
    external = case_data if mode not in {"internal_hole", "inactive_outlet"} else None
    if external is not None:
        external["scenario"]["boundary"] = dict(
            mode="explicit_outlets",
            outlets=[dict(outlet_id="X", cell_index=1, face="row_plus")],
        )
        external["solver"]["parameters"]["outlet_rate_per_s"] = {"X": 0.25}
        DrainageCaseV1.model_validate(external)


@pytest.mark.parametrize("path,value", [
    (("scenario", "numerics", "max_step_ms"), 0),
    (("scenario", "numerics", "max_step_ms"), 2001),
    (("scenario", "numerics", "max_step_ms"), True),
    (("scenario", "numerics", "report_times_ms"), [1000, 2000]),
    (("scenario", "numerics", "report_times_ms"), [0, 1000, 1000, 2000]),
    (("scenario", "numerics", "report_times_ms"), [0, 2000, 1000]),
    (("scenario", "numerics", "report_times_ms"), [0, 1000, 3000]),
    (("scenario", "numerics", "report_times_ms"), [0, 1000]),
    (("scenario", "numerics", "report_times_ms"), [0, -1, 2000]),
    (("scenario", "numerics", "report_times_ms"), [0, True, 2000]),
    (("scenario", "numerics", "mass_abs_tol_m3"), 0),
    (("scenario", "numerics", "mass_rel_tol"), -1),
    (("scenario", "numerics", "depth_abs_tol_m"), -1),
    (("scenario", "numerics", "precision"), "float32"),
    (("scenario", "numerics", "deterministic"), False),
    (("scenario", "numerics", "deterministic"), 1),
    (("scenario", "flood_threshold_m"), 0),
    (("solver", "parameters", "transfers", 0, "to_cell"), 0),
    (("solver", "parameters", "transfers", 0, "to_cell"), 2),
    (("solver", "parameters", "transfers", 0, "rate_per_s"), -0.5),
    (("solver", "parameters", "transfers"), [
        {"from_cell": 0, "to_cell": 1, "rate_per_s": 0.5},
        {"from_cell": 0, "to_cell": 1, "rate_per_s": 0.5},
    ]),
    (("solver", "parameters", "transfers"), [
        {"from_cell": 0, "to_cell": 1, "rate_per_s": 0.5},
        {"from_cell": 1, "to_cell": 0, "rate_per_s": 0.8},
    ]),
    (("source_kind",), "external"),
    (("sensitivity", "capacity_multipliers"), [0.5, 1.0]),
    (("sensitivity", "capacity_multipliers"), [0.5, 1.0, 1.5, 1.5]),
    (("sensitivity", "capacity_multipliers"), [0.5, 1.0, 1.5, 0.0]),
    (("sensitivity", "reoptimize"), True),
    (("sensitivity", "reoptimize"), 0),
    (("optimization", "max_evaluations"), 0),
    (("optimization", "objective_quantum_m3_s"), 0),
])
def test_reject_invalid_numerics(transfer_data, case_data, path, value):
    """Proves: invalid clocks, tolerances, proxy transfer limits and search/sensitivity settings fail.
    Does not prove: numerical convergence or physical hydraulic stability.
    """
    _replace(transfer_data, path, value)
    with pytest.raises(ValidationError):
        DrainageCaseV1.model_validate(transfer_data)
    # An in-bounds inactive cell is also invalid as a proxy endpoint.
    if path == ("solver", "parameters", "transfers", 0, "to_cell"):
        case_data["solver"]["parameters"]["transfers"] = [
            {"from_cell": 0, "to_cell": 3, "rate_per_s": 0.5}
        ]
        with pytest.raises(ValidationError, match="must be in bounds and active"):
            DrainageCaseV1.model_validate(case_data)
