"""Cross-field validators and deterministic JSON/geometry helpers.

Validation consumes upstream geometry; it neither reprojects nor infers terrain
or hydraulic parameters. Output checks validate reported data, not solver physics.
"""

from __future__ import annotations

from collections import defaultdict, deque
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from typing import TYPE_CHECKING, Sequence, TypeVar

if TYPE_CHECKING:
    from .contracts import (
        AffineV1, BoundaryV1, CandidateDrainV1, CrsV1, DrainageCaseV1,
        DrainageRunV1, DrainCatalogV1, GridMetadataV1, MassBalanceLedgerV1,
        MassBalanceRowV1, OptimizationResultV1, RainfallV1, RunManifestV1,
        ScenarioDefinitionV1, ScenarioResultV1, SensitivityCaseV1,
        SensitivityResultV1, SyntheticStorageParamsV1, TerrainGridV1,
    )

T = TypeVar("T")
_FACE_OFFSETS = {
    "row_minus": (-1, 0),
    "row_plus": (1, 0),
    "col_minus": (0, -1),
    "col_plus": (0, 1),
}
_REQUIRED_MULTIPLIERS = {0.5, 1.0, 1.5}


def require_boolean(value: object) -> bool:
    """Literal[True/False] also needs a type check to reject integer 1/0."""
    if type(value) is not bool:
        raise ValueError("expected a JSON boolean")
    return value


def validate_identifier(value: str) -> None:
    if not isinstance(value, str) or re.fullmatch(r"[A-Za-z0-9_-]+", value) is None:
        raise ValueError("expected a nonempty ASCII identifier")


def require_unique(values: Sequence[T], label: str) -> None:
    if len(set(values)) != len(values):
        raise ValueError(f"duplicate {label}")


def mm_per_hr_to_m_per_s(rate: float) -> float:
    """Convert a finite nonnegative rainfall intensity to SI metres/second."""
    if isinstance(rate, bool) or not isinstance(rate, (int, float)):
        raise ValueError("rainfall intensity must be numeric")
    try:
        finite = math.isfinite(rate)
    except OverflowError as exc:
        raise ValueError("rainfall intensity is outside the finite float range") from exc
    if not finite or rate < 0:
        raise ValueError("rainfall intensity must be finite and nonnegative")
    return rate / 3_600_000


def affine_cell_area_m2(affine: AffineV1) -> float:
    """Absolute determinant of the two metric grid vectors."""
    area = abs(affine.col_dx_m * affine.row_dy_m - affine.row_dx_m * affine.col_dy_m)
    if not math.isfinite(area) or area <= 0:
        raise ValueError("affine must have a finite, strictly positive cell area")
    return area


def affine_cell_center(affine: AffineV1, row: int, col: int) -> tuple[float, float]:
    """Return the metric centre of a zero-based cell; no axis assumptions."""
    if type(row) is not int or type(col) is not int or min(row, col) < 0:
        raise ValueError("row and col must be nonnegative integers")
    x = affine.origin_x_m + (col + 0.5) * affine.col_dx_m + (row + 0.5) * affine.row_dx_m
    y = affine.origin_y_m + (col + 0.5) * affine.col_dy_m + (row + 0.5) * affine.row_dy_m
    if not math.isfinite(x) or not math.isfinite(y):
        raise ValueError("affine produces nonfinite cell centre")
    return x, y


def validate_cell_coordinates(grid: GridMetadataV1, row: int, col: int) -> None:
    if type(row) is not int or type(col) is not int or not (
        0 <= row < grid.rows and 0 <= col < grid.cols
    ):
        raise ValueError("row or col outside grid")


def validate_crs(crs: CrsV1) -> None:
    """Validate declared metadata and reject recognizable angular references.

    The upstream producer attests that its projected CRS is metric. With no
    CRS database or GIS dependency, arbitrary CRS identifiers are not resolved.
    """
    identifier = crs.identifier.strip().upper()
    # Common unambiguously geographic references, including OGC aliases.
    geographic_codes = {"4326", "4258", "4269", "4267", "4230", "4979", "4047"}
    epsg = re.search(r"EPSG(?::|/)+(?:(?:0):?|0/)?(\d+)$", identifier)
    if (
        (epsg and epsg.group(1) in geographic_codes)
        or "CRS84" in identifier
        or "CRS:84" in identifier
        or identifier.startswith(("GEOGCRS[", "GEOGCS[", "GEOGRAPHICCRS["))
        or identifier in {"WGS84", "WGS 84", "LATLON", "LONLAT"}
        or "+PROJ=LONGLAT" in identifier
        or "+PROJ=LATLONG" in identifier
    ):
        raise ValueError("angular geographic CRS is unsupported; supply a metric grid")
    if crs.kind == "local_metric" and identifier.startswith("EPSG:"):
        raise ValueError("local_metric requires a local reference identifier")


def validate_masked_raster(
    grid: GridMetadataV1, values: Sequence[object], label: str
) -> None:
    if len(values) != grid.rows * grid.cols:
        raise ValueError(f"{label} length must equal rows * cols")
    for index, (active, value) in enumerate(zip(grid.active_mask, values, strict=True)):
        if active != (value is not None):
            raise ValueError(f"{label}[{index}] contradicts active_mask (NoData must be null)")


def validate_grid_metadata(grid: GridMetadataV1) -> None:
    count = grid.rows * grid.cols
    if len(grid.active_mask) != count:
        raise ValueError("active_mask length must equal rows * cols")
    if not any(grid.active_mask):
        raise ValueError("at least one grid cell must be active")
    validate_masked_raster(grid, grid.evaluation_fraction, "evaluation_fraction")
    area = affine_cell_area_m2(grid.affine)
    try:
        evaluated = math.fsum(
            area * fraction for fraction in grid.evaluation_fraction if fraction is not None
        )
    except OverflowError as exc:
        raise ValueError("evaluated area is not finite") from exc
    if not math.isfinite(evaluated) or evaluated <= 0:
        raise ValueError("total evaluated area must be finite and positive")
    # Check the extrema of the affine at cell centres without performing GIS.
    for row in (0, grid.rows - 1):
        for col in (0, grid.cols - 1):
            affine_cell_center(grid.affine, row, col)


def validate_terrain(grid: TerrainGridV1) -> None:
    for name in ("elevation_m", "land_cover", "permeable_fraction"):
        validate_masked_raster(grid, getattr(grid, name), name)
    if len(grid.drain_eligible_mask) != grid.rows * grid.cols:
        raise ValueError("drain_eligible_mask length must equal rows * cols")
    if any(e and not a for e, a in zip(grid.drain_eligible_mask, grid.active_mask, strict=True)):
        raise ValueError("drain_eligible_mask must be a subset of active_mask")


def validate_report_times(times: Sequence[int], duration_ms: int | None = None) -> None:
    if len(times) < 2 or times[0] != 0:
        raise ValueError("report_times_ms must start at zero and contain the endpoint")
    if any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError("report_times_ms must be strictly increasing")
    if duration_ms is not None and times[-1] != duration_ms:
        raise ValueError("report_times_ms must end at duration_ms")


def validate_rainfall(
    rainfall: RainfallV1, duration_ms: int | None = None, grid: GridMetadataV1 | None = None
) -> None:
    cursor = 0
    for interval in rainfall.intervals:
        if interval.start_ms != cursor or interval.end_ms <= interval.start_ms:
            raise ValueError("rainfall intervals must be ordered and contiguous from zero")
        cursor = interval.end_ms
        rate = interval.rate_m_per_s
        if rainfall.mode == "uniform" and isinstance(rate, list):
            raise ValueError("uniform rainfall requires a scalar rate")
        if rainfall.mode == "raster":
            if not isinstance(rate, list):
                raise ValueError("raster rainfall requires an array of rates")
            if grid is not None:
                validate_masked_raster(grid, rate, "raster rainfall")
    if duration_ms is not None and cursor != duration_ms:
        raise ValueError("rainfall intervals must cover duration_ms exactly")


def validate_boundary(boundary: BoundaryV1) -> None:
    if boundary.mode == "closed" and boundary.outlets:
        raise ValueError("closed boundary cannot have outlets")
    if boundary.mode == "explicit_outlets" and not boundary.outlets:
        raise ValueError("explicit_outlets boundary requires at least one outlet")
    require_unique([outlet.outlet_id for outlet in boundary.outlets], "outlet ID")
    require_unique(
        [(outlet.cell_index, outlet.face) for outlet in boundary.outlets], "outlet face"
    )


def _active_cell(grid: GridMetadataV1, index: int, label: str) -> None:
    if not 0 <= index < len(grid.active_mask) or not grid.active_mask[index]:
        raise ValueError(f"{label}: cell {index} must be in bounds and active")


def _exterior_inactive_cells(grid: GridMetadataV1) -> set[int]:
    """Find inactive cells connected to the raster exterior by cell faces.

    An internal NoData hole is not an exterior outlet. This is a mask
    consistency check only; it does not modify terrain or derive flow routes.
    """
    rows, cols = grid.rows, grid.cols
    exterior: set[int] = set()
    queue: deque[int] = deque()
    for index, active in enumerate(grid.active_mask):
        if active:
            continue
        row, col = divmod(index, cols)
        if row in (0, rows - 1) or col in (0, cols - 1):
            exterior.add(index)
            queue.append(index)
    while queue:
        row, col = divmod(queue.popleft(), cols)
        for dr, dc in _FACE_OFFSETS.values():
            r, c = row + dr, col + dc
            if 0 <= r < rows and 0 <= c < cols:
                index = r * cols + c
                if not grid.active_mask[index] and index not in exterior:
                    exterior.add(index)
                    queue.append(index)
    return exterior


def validate_outlet_faces(grid: GridMetadataV1, boundary: BoundaryV1) -> None:
    if not boundary.outlets:
        return
    exterior = _exterior_inactive_cells(grid)
    for outlet in boundary.outlets:
        _active_cell(grid, outlet.cell_index, f"outlet {outlet.outlet_id}")
        row, col = divmod(outlet.cell_index, grid.cols)
        dr, dc = _FACE_OFFSETS[outlet.face]
        r, c = row + dr, col + dc
        if 0 <= r < grid.rows and 0 <= c < grid.cols:
            if r * grid.cols + c not in exterior:
                raise ValueError(f"outlet {outlet.outlet_id} must face the domain exterior")


def candidate_conflict_pairs(catalog: DrainCatalogV1) -> tuple[tuple[str, str], ...]:
    """Return sorted, unique, undirected explicit and shared-footprint conflicts."""
    drains = [*catalog.existing, *catalog.candidates]
    require_unique([drain.drain_id for drain in drains], "drain ID")
    occupied: set[int] = set()
    for drain in catalog.existing:
        cells = {cell.cell_index for cell in drain.footprint}
        if cells & occupied:
            raise ValueError("existing drains have overlapping footprints")
        occupied.update(cells)
    ids = {candidate.drain_id for candidate in catalog.candidates}
    pairs: set[tuple[str, str]] = set()
    by_cell: dict[int, list[str]] = defaultdict(list)
    for candidate in catalog.candidates:
        for conflict in candidate.conflicts_with:
            if conflict == candidate.drain_id or conflict not in ids:
                raise ValueError(f"{candidate.drain_id}: invalid conflict ID {conflict!r}")
            a, b = sorted((candidate.drain_id, conflict))
            pairs.add((a, b))
        for cell in candidate.footprint:
            if cell.cell_index in occupied:
                raise ValueError(f"candidate {candidate.drain_id} overlaps an existing drain")
            for other in by_cell[cell.cell_index]:
                a, b = sorted((candidate.drain_id, other))
                pairs.add((a, b))
            by_cell[cell.cell_index].append(candidate.drain_id)
    return tuple(sorted(pairs))


def normalized_candidates(catalog: DrainCatalogV1) -> list[CandidateDrainV1]:
    neighbors: dict[str, set[str]] = defaultdict(set)
    for a, b in candidate_conflict_pairs(catalog):
        neighbors[a].add(b)
        neighbors[b].add(a)
    # Copy rather than modifying candidate objects supplied by a caller.
    return [
        candidate.model_copy(update={"conflicts_with": sorted(neighbors[candidate.drain_id])})
        for candidate in catalog.candidates
    ]


def validate_catalog_cells(
    grid: GridMetadataV1, catalog: DrainCatalogV1, *, eligibility: list[bool] | None = None
) -> None:
    candidate_conflict_pairs(catalog)
    for drain in [*catalog.existing, *catalog.candidates]:
        for cell in drain.footprint:
            _active_cell(grid, cell.cell_index, f"drain {drain.drain_id}")
    if eligibility is not None:
        for candidate in catalog.candidates:
            if any(not eligibility[cell.cell_index] for cell in candidate.footprint):
                raise ValueError(f"candidate {candidate.drain_id} has an ineligible footprint")


def validate_synthetic_parameters(
    grid: GridMetadataV1,
    boundary: BoundaryV1,
    params: SyntheticStorageParamsV1,
    max_step_ms: int,
) -> None:
    rates: dict[int, list[float]] = defaultdict(list)
    for link in params.transfers:
        _active_cell(grid, link.from_cell, "transfer source")
        _active_cell(grid, link.to_cell, "transfer destination")
        rates[link.from_cell].append(link.rate_per_s)
    outlets = {outlet.outlet_id: outlet.cell_index for outlet in boundary.outlets}
    if set(params.outlet_rate_per_s) != set(outlets):
        raise ValueError("proxy outlet_rate_per_s IDs must exactly match declared outlet IDs")
    for outlet_id, rate in params.outlet_rate_per_s.items():
        rates[outlets[outlet_id]].append(rate)
    for cell, cell_rates in rates.items():
        try:
            total_rate = math.fsum(cell_rates)
            fraction = total_rate * (max_step_ms / 1000)
        except OverflowError as exc:
            raise ValueError(f"nonfinite transfer rate or timestep at cell {cell}") from exc
        if not math.isfinite(fraction) or fraction > 1:
            bound_s = 1 / total_rate if total_rate else math.inf
            raise ValueError(
                f"proxy max_step_ms violates outgoing transfer positivity at cell {cell}; "
                f"maximum step is {bound_s:g} s"
            )


def validate_multipliers(multipliers: Sequence[float]) -> None:
    require_unique(multipliers, "capacity multiplier")
    if not _REQUIRED_MULTIPLIERS.issubset(multipliers):
        raise ValueError("capacity multipliers must include 0.5, 1.0 and 1.5")


def validate_case(case: DrainageCaseV1) -> None:
    from .contracts import SyntheticStorageParamsV1

    grid, scenario = case.grid, case.scenario
    validate_masked_raster(grid, scenario.initial_depth_m, "initial_depth_m")
    validate_report_times(scenario.numerics.report_times_ms, scenario.duration_ms)
    validate_rainfall(scenario.rainfall, scenario.duration_ms, grid)
    if scenario.infiltration.mode == "constant_capacity_by_cover":
        active_classes = {cover for cover in grid.land_cover if cover is not None}
        missing = active_classes - scenario.infiltration.capacity_m_per_s_by_cover.keys()
        if missing:
            raise ValueError(f"infiltration mapping missing land-cover classes: {sorted(missing)}")
    validate_outlet_faces(grid, scenario.boundary)
    validate_catalog_cells(grid, case.catalog, eligibility=grid.drain_eligible_mask)
    if case.solver.solver_id == "synthetic_storage_v1":
        if case.source_kind != "synthetic":
            raise ValueError("synthetic_storage_v1 requires source_kind='synthetic'")
        if not case.catalog.illustrative:
            raise ValueError("synthetic drainage catalog must be illustrative")
        params = case.solver.parameters
        if not isinstance(params, SyntheticStorageParamsV1):
            raise ValueError("synthetic_storage_v1 requires SyntheticStorageParamsV1")
        validate_synthetic_parameters(grid, scenario.boundary, params, scenario.numerics.max_step_ms)


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict:
    result: dict = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"duplicate JSON key: {name!r}")
        result[name] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"nonfinite JSON constant: {value}")


def parse_json(json_data: str | bytes | bytearray) -> object:
    """Parse JSON consistently, rejecting duplicate keys and NaN/Infinity."""
    return json.loads(
        json_data, object_pairs_hook=_unique_json_object,
        parse_constant=_reject_json_constant,
    )


def load_case(path: str | Path) -> DrainageCaseV1:
    """Read and validate a UTF-8 case; reject ambiguous duplicate JSON keys."""
    from .contracts import DrainageCaseV1

    return DrainageCaseV1.model_validate_json(Path(path).read_text(encoding="utf-8"))


def canonical_case_sha256(case: DrainageCaseV1) -> str:
    """Hash validated JSON in UTF-8 with sorted keys and canonical set-like lists.

    Row-major arrays, reporting times and rainfall interval order are retained.
    Candidate/footprint/catalog/transfer/outlet/multiplier order is nonsemantic.
    Revalidate a dump to detect an absent or mutated contract before hashing.
    """
    from .contracts import DrainageCaseV1

    validated = DrainageCaseV1.model_validate(case.model_dump(mode="python"))
    data = validated.model_dump(mode="json")
    for kind in ("existing", "candidates"):
        data["catalog"][kind].sort(key=lambda drain: drain["drain_id"])
        for drain in data["catalog"][kind]:
            drain["footprint"].sort(key=lambda cell: cell["cell_index"])
    data["scenario"]["boundary"]["outlets"].sort(key=lambda outlet: outlet["outlet_id"])
    if validated.solver.solver_id == "synthetic_storage_v1":
        data["solver"]["parameters"]["transfers"].sort(
            key=lambda link: (link["from_cell"], link["to_cell"])
        )
    data["sensitivity"]["capacity_multipliers"].sort()
    # +0.0 and -0.0 carry the same physical meaning.
    def normalize_zero(value: object) -> object:
        if isinstance(value, float) and value == 0:
            return 0.0
        if isinstance(value, list):
            return [normalize_zero(item) for item in value]
        if isinstance(value, dict):
            return {key: normalize_zero(item) for key, item in value.items()}
        return value

    canonical = json.dumps(
        normalize_zero(data), sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        allow_nan=False,
    )
    return sha256(canonical.encode("utf-8")).hexdigest()


# Result validation. These checks audit the relationships in a serialized
# report. Native-step physics and independent numerical audits belong to PR #3.


def validate_scenario_ids(definition: ScenarioDefinitionV1) -> None:
    require_unique(definition.active_existing_ids, "existing drain ID")
    require_unique(definition.selected_candidate_ids, "selected drain ID")
    if set(definition.active_existing_ids) & set(definition.selected_candidate_ids):
        raise ValueError("existing and selected drainage IDs must be disjoint")


def validate_scenario_pair(
    baseline: ScenarioDefinitionV1, with_drains: ScenarioDefinitionV1
) -> None:
    if baseline.selected_candidate_ids:
        raise ValueError("baseline must have no proposed drains")
    if baseline.capacity_multiplier != 1 or with_drains.capacity_multiplier != 1:
        raise ValueError("both published comparison scenarios must use nominal capacity")
    if set(baseline.active_existing_ids) != set(with_drains.active_existing_ids):
        raise ValueError("comparison must preserve the existing drain selection")


def _validate_selection(catalog: DrainCatalogV1, ids: Sequence[str], budget: int) -> None:
    require_unique(ids, "selected drain ID")
    selected = set(ids)
    candidates = {candidate.drain_id: candidate for candidate in catalog.candidates}
    if not selected <= candidates.keys():
        raise ValueError("unknown selected drain ID")
    if any(a in selected and b in selected for a, b in catalog.conflict_pairs):
        raise ValueError("selected drains have a conflict")
    if sum(candidates[drain_id].cost_paise for drain_id in selected) > budget:
        raise ValueError("selected drains exceed budget")


def validate_manifest(manifest: RunManifestV1) -> None:
    from .contracts import SyntheticStorageParamsV1

    definitions = manifest.scenario_definitions
    validate_report_times(manifest.numerical_settings.report_times_ms, definitions.duration_ms)
    validate_rainfall(manifest.rainfall, definitions.duration_ms, manifest.geometry)
    validate_masked_raster(manifest.geometry, manifest.initial_conditions, "initial_conditions")
    validate_outlet_faces(manifest.geometry, manifest.boundary_conditions)
    validate_catalog_cells(manifest.geometry, manifest.catalog_snapshot)
    existing = {drain.drain_id for drain in manifest.catalog_snapshot.existing}
    if set(definitions.baseline.active_existing_ids) != existing:
        raise ValueError("manifest must activate every existing drain")
    _validate_selection(
        manifest.catalog_snapshot, definitions.with_drains.selected_candidate_ids,
        manifest.optimization_settings.budget_paise,
    )
    if not manifest.illustrative:
        raise ValueError("v1 drainage results must be explicitly illustrative")
    if manifest.solver_id == "synthetic_storage_v1":
        if not manifest.synthetic or not manifest.catalog_snapshot.illustrative:
            raise ValueError("proxy manifest and catalog must be labeled synthetic/illustrative")
        if manifest.validation_datasets:
            raise ValueError("synthetic proxy has no observational validation datasets")
        if not isinstance(manifest.solver_parameters, SyntheticStorageParamsV1):
            raise ValueError("incorrect proxy parameter schema")
        validate_synthetic_parameters(
            manifest.geometry, manifest.boundary_conditions, manifest.solver_parameters,
            manifest.numerical_settings.max_step_ms,
        )


def _assert_close(actual: float, expected: float, label: str, tolerance: float) -> None:
    if not math.isfinite(expected) or abs(actual - expected) > tolerance:
        raise ValueError(f"{label} is inconsistent ({actual!r} versus {expected!r})")


def _arithmetic_tolerance(*values: float) -> float:
    """Only tolerate rounding when checking serialized arithmetic identities."""
    return 16 * max(math.ulp(value) for value in values)


def validate_mass_row(row: MassBalanceRowV1) -> None:
    if row.end_ms <= row.start_ms:
        raise ValueError("mass-balance interval must have positive duration")
    terms = (
        row.rainfall_m3, -row.delta_storage_m3, -row.infiltration_m3,
        -row.drainage_m3, -row.boundary_outflow_m3,
    )
    try:
        expected = math.fsum(terms)
        drained = math.fsum(row.drainage_by_id_m3.values())
        outflow = math.fsum(row.outflow_by_id_m3.values())
    except OverflowError as exc:
        raise ValueError("mass-balance arithmetic overflow") from exc
    _assert_close(row.residual_m3, expected, "mass residual", _arithmetic_tolerance(*terms))
    _assert_close(
        row.drainage_m3, drained, "drainage_by_id total",
        _arithmetic_tolerance(row.drainage_m3, drained),
    )
    _assert_close(
        row.boundary_outflow_m3, outflow, "outflow_by_id total",
        _arithmetic_tolerance(row.boundary_outflow_m3, outflow),
    )
    if row.passed != (abs(row.residual_m3) <= row.allowed_residual_m3):
        raise ValueError("mass-balance passed flag contradicts residual and tolerance")


def validate_ledger(ledger: MassBalanceLedgerV1) -> None:
    cursor = 0
    for row in ledger.intervals:
        if row.start_ms != cursor:
            raise ValueError("ledger intervals must be contiguous from zero")
        cursor = row.end_ms
    cumulative = ledger.cumulative
    if cumulative.start_ms != 0 or cumulative.end_ms != cursor:
        raise ValueError("cumulative ledger must span the reporting intervals")
    _assert_close(
        cumulative.delta_storage_m3, ledger.final_storage_m3 - ledger.initial_storage_m3,
        "cumulative storage change",
        _arithmetic_tolerance(ledger.final_storage_m3, ledger.initial_storage_m3),
    )
    for field in ("rainfall_m3", "infiltration_m3", "drainage_m3", "boundary_outflow_m3"):
        expected = math.fsum(getattr(row, field) for row in ledger.intervals)
        actual = getattr(cumulative, field)
        _assert_close(actual, expected, f"cumulative {field}", _arithmetic_tolerance(actual, expected))
    for field in ("drainage_by_id_m3", "outflow_by_id_m3"):
        totals: dict[str, list[float]] = defaultdict(list)
        for row in ledger.intervals:
            for identifier, volume in getattr(row, field).items():
                totals[identifier].append(volume)
        cumulative_by_id = getattr(cumulative, field)
        if set(cumulative_by_id) != set(totals):
            raise ValueError(f"cumulative {field} IDs differ from interval IDs")
        for identifier, volumes in totals.items():
            actual, expected = cumulative_by_id[identifier], math.fsum(volumes)
            _assert_close(actual, expected, field, _arithmetic_tolerance(actual, expected))
    if ledger.max_cumulative_abs_residual_m3 < abs(cumulative.residual_m3):
        raise ValueError("maximum cumulative residual excludes final residual")
    if ledger.all_checks_passed and (
        not cumulative.passed or any(not row.passed for row in ledger.intervals)
    ):
        raise ValueError("successful ledger contains a failed mass-balance row")


def validate_scenario_result(result: ScenarioResultV1) -> None:
    times = [frame.time_ms for frame in result.frames]
    validate_report_times(times)
    if result.scenario_name == "baseline" and (
        result.selected_candidate_ids or result.capacity_multiplier != 1
    ):
        raise ValueError("baseline cannot select or scale proposed drains")
    if [(row.start_ms, row.end_ms) for row in result.ledger.intervals] != list(zip(times, times[1:])):
        raise ValueError("ledger intervals must align with frame times")
    for actual, expected in (
        (result.frames[0].storage_m3, result.ledger.initial_storage_m3),
        (result.frames[-1].storage_m3, result.ledger.final_storage_m3),
        (result.summary.final_storage_m3, result.ledger.final_storage_m3),
    ):
        _assert_close(actual, expected, "reported storage", _arithmetic_tolerance(actual, expected))
    if result.summary.time_of_peak_depth_ms not in times:
        raise ValueError("peak depth timestamp must be a reporting time")


def _validate_reduction(baseline: float, selected: float, reduction: float, fraction: float | None) -> None:
    _assert_close(reduction, baseline - selected, "objective reduction", _arithmetic_tolerance(baseline, selected))
    if baseline == 0:
        if fraction is not None:
            raise ValueError("zero baseline requires null objective_reduction_fraction")
    elif fraction is None:
        raise ValueError("positive baseline requires objective_reduction_fraction")
    else:
        expected = reduction / baseline
        _assert_close(fraction, expected, "objective reduction fraction", _arithmetic_tolerance(fraction, expected))


def validate_optimization_result(result: OptimizationResultV1) -> None:
    require_unique(result.selected_ids, "selected drain ID")
    ids = [drain.drain_id for drain in result.selected_drains]
    require_unique(ids, "selected drain record")
    if set(result.selected_ids) != set(ids):
        raise ValueError("selected_ids and selected_drains differ")
    if result.total_cost_paise != sum(drain.cost_paise for drain in result.selected_drains):
        raise ValueError("total_cost_paise differs from selected drain costs")
    if result.remaining_budget_paise != result.budget_paise - result.total_cost_paise:
        raise ValueError("remaining_budget_paise contradicts budget and cost")
    if result.optimality_proven != (result.algorithm == "exact_enumeration"):
        raise ValueError("only completed exact enumeration may claim proven optimality")
    _validate_reduction(
        result.baseline_objective_m3_s, result.selected_objective_m3_s,
        result.objective_reduction_m3_s, result.objective_reduction_fraction,
    )


def validate_sensitivity_case(case: SensitivityCaseV1) -> None:
    if case.mass_balance_passed != case.ledger.all_checks_passed:
        raise ValueError("sensitivity mass-balance flag differs from ledger")
    for actual, expected in (
        (case.final_storage_m3, case.ledger.final_storage_m3),
        (case.drainage_m3, case.ledger.cumulative.drainage_m3),
    ):
        _assert_close(actual, expected, "sensitivity ledger total", _arithmetic_tolerance(actual, expected))


def validate_sensitivity_result(result: SensitivityResultV1) -> None:
    require_unique(result.selected_ids, "sensitivity selected drain ID")
    validate_multipliers(result.multipliers)
    validate_multipliers([case.multiplier for case in result.cases])
    if set(result.multipliers) != {case.multiplier for case in result.cases}:
        raise ValueError("sensitivity cases must match multipliers exactly")
    nominal = next(case for case in result.cases if case.multiplier == 1.0)
    for metric in type(result.bounds).model_fields:
        values = [getattr(case, metric) for case in result.cases]
        bound = getattr(result.bounds, metric)
        if (bound.minimum, bound.nominal, bound.maximum) != (
            min(values), getattr(nominal, metric), max(values)
        ):
            raise ValueError(f"sensitivity {metric} bounds must reflect the evaluated cases")


def _validate_published_tolerances(ledger: MassBalanceLedgerV1, manifest: RunManifestV1) -> None:
    """Check published row tolerances against the declared numerical settings."""
    numerics = manifest.numerical_settings
    for row in [*ledger.intervals, ledger.cumulative]:
        scale = max(
            row.rainfall_m3,
            abs(row.delta_storage_m3) + row.infiltration_m3 + row.drainage_m3
            + row.boundary_outflow_m3,
        )
        allowed = numerics.mass_abs_tol_m3 + numerics.mass_rel_tol * scale
        _assert_close(
            row.allowed_residual_m3, allowed, "declared mass tolerance",
            _arithmetic_tolerance(row.allowed_residual_m3, allowed),
        )


def validate_run(run: DrainageRunV1) -> None:
    from .contracts import ILLUSTRATIVE_DISCLAIMER, SYNTHETIC_DISCLAIMER

    manifest = run.manifest
    if ILLUSTRATIVE_DISCLAIMER not in run.disclaimer:
        raise ValueError("run disclaimer must include the illustrative uncertainty wording")
    if manifest.solver_id == "synthetic_storage_v1" and SYNTHETIC_DISCLAIMER not in run.disclaimer:
        raise ValueError("proxy disclaimer must identify synthetic transfers and fixtures")
    if run.grid != manifest.geometry or run.time_ms != manifest.numerical_settings.report_times_ms:
        raise ValueError("run grid/time must match manifest")
    validate_scenario_pair(run.baseline, run.with_drains)
    for name, result in (("baseline", run.baseline), ("with_drains", run.with_drains)):
        definition = getattr(manifest.scenario_definitions, name)
        if result.scenario_name != name or (
            set(result.active_existing_ids) != set(definition.active_existing_ids)
            or set(result.selected_candidate_ids) != set(definition.selected_candidate_ids)
            or result.capacity_multiplier != definition.capacity_multiplier
        ):
            raise ValueError(f"{name} contradicts manifest scenario definition")
        if [frame.time_ms for frame in result.frames] != run.time_ms:
            raise ValueError(f"{name} frames are not synchronized")
        if result.frames[0].depth_m != manifest.initial_conditions:
            raise ValueError(f"{name} initial depth contradicts manifest")
        for frame in result.frames:
            validate_masked_raster(run.grid, frame.depth_m, f"{name} depth_m")
        if not result.ledger.all_checks_passed:
            raise ValueError("cannot publish a failed scenario as a successful drainage run")
        _validate_published_tolerances(result.ledger, manifest)
    comparison = run.comparison
    for series in (
        comparison.depth_reduction_m, comparison.flooded_area_reduction_m2,
        comparison.storage_reduction_m3, comparison.excess_volume_reduction_m3,
    ):
        if len(series) != len(run.time_ms):
            raise ValueError("comparison series must match the shared reporting clock")
    for raster in comparison.depth_reduction_m:
        validate_masked_raster(run.grid, raster, "depth_reduction_m")
    optimization = run.optimization
    selected = set(run.with_drains.selected_candidate_ids)
    if set(optimization.selected_ids) != selected or set(run.sensitivity.selected_ids) != selected:
        raise ValueError("optimization, with_drains and sensitivity must share selected IDs")
    if optimization.budget_paise != manifest.optimization_settings.budget_paise:
        raise ValueError("optimization cost ledger budget contradicts manifest")
    catalog = {candidate.drain_id: candidate for candidate in manifest.catalog_snapshot.candidates}
    for drain in optimization.selected_drains:
        candidate = catalog[drain.drain_id]
        if (
            drain.cost_paise != candidate.cost_paise
            or drain.capacity_m3_per_s != candidate.capacity_m3_per_s
            or drain.label != candidate.label
            or sorted((cell.cell_index, cell.weight) for cell in drain.footprint)
            != sorted((cell.cell_index, cell.weight) for cell in candidate.footprint)
        ):
            raise ValueError("selected drain record contradicts catalog")
    if set(run.sensitivity.multipliers) != set(manifest.sensitivity_settings.capacity_multipliers):
        raise ValueError("sensitivity multipliers contradict manifest")
    for case in run.sensitivity.cases:
        if not case.mass_balance_passed:
            raise ValueError("cannot publish a failed sensitivity case")
        _validate_published_tolerances(case.ledger, manifest)
        if [(row.start_ms, row.end_ms) for row in case.ledger.intervals] != list(zip(run.time_ms, run.time_ms[1:])):
            raise ValueError("sensitivity ledger intervals are not synchronized")
    nominal = next(case for case in run.sensitivity.cases if case.multiplier == 1.0)
    if nominal.ledger != run.with_drains.ledger or nominal.objective_m3_s != run.with_drains.summary.objective_m3_s:
        raise ValueError("nominal sensitivity must match the with_drains result")
