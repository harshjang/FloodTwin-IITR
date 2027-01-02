"""Version 1.0 wire contracts for drainage decision support.

Rasters are flat row-major arrays. Null means inactive/NoData, never a depth
of zero. Fields name their SI units; integer milliseconds and paise avoid
clock and currency ambiguity. No contract performs a hydraulic simulation.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    SerializeAsAny,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)

from . import validation as checks


def _nonblank(value: str) -> str:
    if not value.strip():
        raise ValueError("text must not be blank")
    return value


Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]+$")]
Text = Annotated[str, AfterValidator(_nonblank)]
Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
PositiveInt = Annotated[int, Field(gt=0)]
NonNegativeInt = Annotated[int, Field(ge=0)]
PositiveFloat = Annotated[float, Field(gt=0)]
NonNegativeFloat = Annotated[float, Field(ge=0)]
Fraction = Annotated[float, Field(ge=0, le=1)]
Raster = list[float | None]
NonNegativeRaster = list[NonNegativeFloat | None]
Face = Literal["row_minus", "row_plus", "col_minus", "col_plus"]
ScenarioName = Literal["baseline", "with_drains"]

ILLUSTRATIVE_DISCLAIMER = (
    "These results are illustrative scenario comparisons using assumed drainage capacities "
    "and costs. Capacity sensitivity represents the response to specified parameter changes. "
    "It is not a statistical confidence interval, a calibrated campus flood prediction, "
    "an engineering construction recommendation, or an official flood warning."
)
SYNTHETIC_DISCLAIMER = "All hydraulic transfers and fixtures are synthetic."


class ContractModel(BaseModel):
    """Strict common base for all serialized contracts."""

    model_config = ConfigDict(
        extra="forbid", strict=True, allow_inf_nan=False, protected_namespaces=()
    )

    @classmethod
    def model_validate_json(
        cls, json_data: str | bytes | bytearray, **kwargs: Any
    ) -> Self:
        """Use one strict JSON parser across the supported Pydantic 2.x range.

        Standard JSON parsing preserves scientific-notation numbers even with
        early Pydantic 2.0 releases and rejects duplicate keys and nonfinite
        constants before field validation.
        """
        try:
            data = checks.parse_json(json_data)
        except ValueError as exc:
            raise ValidationError.from_exception_data(
                cls.__name__,
                [{"type": "value_error", "loc": (), "input": json_data,
                  "ctx": {"error": exc}}],
            ) from exc
        return cls.model_validate(data, **kwargs)


class CrsV1(ContractModel):
    kind: Literal["projected_metric", "local_metric"]
    identifier: Text
    horizontal_unit: Literal["m"]
    axis_order: Literal["xy"]

    @model_validator(mode="after")
    def check_metadata(self) -> Self:
        checks.validate_crs(self)
        return self


class AffineV1(ContractModel):
    """Origin is the corner of (row=0, col=0); vectors are in metres."""

    origin_x_m: float
    origin_y_m: float
    col_dx_m: float
    col_dy_m: float
    row_dx_m: float
    row_dy_m: float

    @model_validator(mode="after")
    def check_area(self) -> Self:
        checks.affine_cell_area_m2(self)
        return self

    @property
    def cell_area_m2(self) -> float:
        return checks.affine_cell_area_m2(self)

    def cell_center(self, row: int, col: int) -> tuple[float, float]:
        return checks.affine_cell_center(self, row, col)


class GridMetadataV1(ContractModel):
    grid_id: Identifier
    rows: PositiveInt
    cols: PositiveInt
    crs: CrsV1
    affine: AffineV1
    vertical_datum: Text
    active_mask: list[bool]
    evaluation_fraction: list[Fraction | None]

    @model_validator(mode="after")
    def check_grid(self) -> Self:
        checks.validate_grid_metadata(self)
        return self

    @property
    def cell_area_m2(self) -> float:
        return self.affine.cell_area_m2

    def cell_center(self, row: int, col: int) -> tuple[float, float]:
        checks.validate_cell_coordinates(self, row, col)
        return self.affine.cell_center(row, col)


class TerrainGridV1(GridMetadataV1):
    elevation_m: Raster
    land_cover: list[Identifier | None]
    permeable_fraction: list[Fraction | None]
    drain_eligible_mask: list[bool]
    source_reference: Text

    @model_validator(mode="after")
    def check_terrain(self) -> Self:
        checks.validate_terrain(self)
        return self


class RainIntervalV1(ContractModel):
    start_ms: NonNegativeInt
    end_ms: PositiveInt
    rate_m_per_s: NonNegativeFloat | NonNegativeRaster

    @model_validator(mode="after")
    def check_interval(self) -> Self:
        if self.end_ms <= self.start_ms:
            raise ValueError("rainfall interval end_ms must exceed start_ms")
        return self


class RainfallV1(ContractModel):
    mode: Literal["uniform", "raster"]
    intervals: Annotated[list[RainIntervalV1], Field(min_length=1)]

    @model_validator(mode="after")
    def check_series(self) -> Self:
        checks.validate_rainfall(self)
        return self


class InfiltrationV1(ContractModel):
    mode: Literal["disabled", "constant_capacity_by_cover"]
    capacity_m_per_s_by_cover: dict[Identifier, NonNegativeFloat]
    multiplier: NonNegativeFloat

    @model_validator(mode="after")
    def check_mode(self) -> Self:
        if self.mode == "disabled" and self.capacity_m_per_s_by_cover:
            raise ValueError("disabled infiltration requires an empty capacity mapping")
        return self


class OutletV1(ContractModel):
    outlet_id: Identifier
    cell_index: NonNegativeInt
    face: Face


class BoundaryV1(ContractModel):
    mode: Literal["closed", "explicit_outlets"]
    outlets: list[OutletV1]

    @model_validator(mode="after")
    def check_outlets(self) -> Self:
        checks.validate_boundary(self)
        return self


class NumericsV1(ContractModel):
    max_step_ms: PositiveInt
    report_times_ms: Annotated[list[NonNegativeInt], Field(min_length=2)]
    mass_abs_tol_m3: PositiveFloat
    mass_rel_tol: NonNegativeFloat
    depth_abs_tol_m: NonNegativeFloat
    precision: Literal["float64"]
    deterministic: Literal[True]

    @field_validator("deterministic", mode="before")
    @classmethod
    def check_boolean(cls, value: object) -> object:
        return checks.require_boolean(value)

    @model_validator(mode="after")
    def check_clock(self) -> Self:
        checks.validate_report_times(self.report_times_ms)
        return self


class ScenarioV1(ContractModel):
    scenario_id: Identifier
    duration_ms: PositiveInt
    initial_depth_m: NonNegativeRaster
    rainfall: RainfallV1
    infiltration: InfiltrationV1
    boundary: BoundaryV1
    flood_threshold_m: PositiveFloat
    numerics: NumericsV1

    @model_validator(mode="after")
    def check_duration(self) -> Self:
        checks.validate_report_times(self.numerics.report_times_ms, self.duration_ms)
        checks.validate_rainfall(self.rainfall, self.duration_ms)
        return self


class FootprintCellV1(ContractModel):
    cell_index: NonNegativeInt
    weight: PositiveInt


class DrainV1(ContractModel):
    drain_id: Identifier
    label: Text
    behavior: Literal["external_capacity_sink"]
    capacity_m3_per_s: PositiveFloat
    footprint: Annotated[list[FootprintCellV1], Field(min_length=1)]

    @model_validator(mode="after")
    def check_footprint(self) -> Self:
        checks.require_unique([cell.cell_index for cell in self.footprint], "footprint cell")
        return self


class CandidateDrainV1(DrainV1):
    cost_paise: PositiveInt
    conflicts_with: list[Identifier]
    assumption_notes: list[str]

    @model_validator(mode="after")
    def check_conflicts(self) -> Self:
        checks.require_unique(self.conflicts_with, "conflicting drain ID")
        if self.drain_id in self.conflicts_with:
            raise ValueError("a candidate cannot conflict with itself")
        return self


class DrainCatalogV1(ContractModel):
    catalog_id: Identifier
    existing: list[DrainV1]
    candidates: list[CandidateDrainV1]
    cost_basis: Text
    capacity_basis: Text
    illustrative: bool

    @model_validator(mode="after")
    def check_catalog(self) -> Self:
        # Compile symmetric conflicts, including explicit incompatibilities.
        self.candidates = checks.normalized_candidates(self)
        return self

    @property
    def conflict_pairs(self) -> tuple[tuple[str, str], ...]:
        return checks.candidate_conflict_pairs(self)


class TransferV1(ContractModel):
    from_cell: NonNegativeInt
    to_cell: NonNegativeInt
    rate_per_s: NonNegativeFloat

    @model_validator(mode="after")
    def check_link(self) -> Self:
        if self.from_cell == self.to_cell:
            raise ValueError("transfer endpoints must be distinct")
        return self


class SolverParametersV1(ContractModel):
    """Base for parameter schemas registered by trusted Python adapters."""


class SyntheticStorageParamsV1(SolverParametersV1):
    transfers: list[TransferV1]
    outlet_rate_per_s: dict[Identifier, NonNegativeFloat]

    @model_validator(mode="after")
    def check_links(self) -> Self:
        checks.require_unique(
            [(link.from_cell, link.to_cell) for link in self.transfers], "directed transfer"
        )
        return self


# JSON never specifies import paths. Future adapters register their strict
# parameter model in Python before parsing an external solver configuration.
_SOLVER_PARAMETER_MODELS: dict[str, type[SolverParametersV1]] = {
    "synthetic_storage_v1": SyntheticStorageParamsV1,
}


def register_solver_parameters(solver_id: str, model: type[SolverParametersV1]) -> None:
    """Register a trusted adapter schema without replacing an existing schema."""
    checks.validate_identifier(solver_id)
    if not isinstance(model, type) or not issubclass(model, SolverParametersV1):
        raise TypeError("solver parameter model must inherit SolverParametersV1")
    existing = _SOLVER_PARAMETER_MODELS.get(solver_id)
    if existing is not None and existing is not model:
        raise ValueError(f"solver parameter schema already registered: {solver_id}")
    _SOLVER_PARAMETER_MODELS[solver_id] = model


def _parse_solver_parameters(value: object, info: ValidationInfo) -> SolverParametersV1:
    solver_id = info.data.get("solver_id")
    schema = _SOLVER_PARAMETER_MODELS.get(solver_id)
    if schema is None:
        raise ValueError(f"unknown solver_id: {solver_id!r}")
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="python")
    return schema.model_validate(value)


SolverParameters = SerializeAsAny[SyntheticStorageParamsV1 | SolverParametersV1]


class SolverConfigV1(ContractModel):
    solver_id: Identifier
    model_family: Text
    model_version: Text
    parameters: SolverParameters
    parameter_assumptions: list[str]

    @field_validator("parameters", mode="before")
    @classmethod
    def check_registered_parameters(
        cls, value: object, info: ValidationInfo
    ) -> SolverParametersV1:
        return _parse_solver_parameters(value, info)


class OptimizationConfigV1(ContractModel):
    budget_paise: NonNegativeInt
    objective: Literal["integrated_excess_volume"]
    search_mode: Literal["auto", "exact", "heuristic"]
    max_evaluations: PositiveInt
    objective_quantum_m3_s: PositiveFloat
    enable_local_refinement: bool


class SensitivityConfigV1(ContractModel):
    capacity_multipliers: list[PositiveFloat]
    reoptimize: Literal[False]
    apply_to: Literal["selected_candidates"]

    @field_validator("reoptimize", mode="before")
    @classmethod
    def check_boolean(cls, value: object) -> object:
        return checks.require_boolean(value)

    @model_validator(mode="after")
    def check_multipliers(self) -> Self:
        checks.validate_multipliers(self.capacity_multipliers)
        return self


class DrainageCaseV1(ContractModel):
    schema_version: Literal["1.0"]
    case_id: Identifier
    description: Text
    source_kind: Literal["synthetic", "external"]
    grid: TerrainGridV1
    scenario: ScenarioV1
    catalog: DrainCatalogV1
    solver: SolverConfigV1
    optimization: OptimizationConfigV1
    sensitivity: SensitivityConfigV1
    assumptions: list[str]
    uncertainty_notes: list[str]

    @model_validator(mode="after")
    def check_case(self) -> Self:
        checks.validate_case(self)
        return self


# Output contracts. These describe independent solver results and do not
# calculate depths, optimize, or execute sensitivity experiments.


class ScenarioDefinitionV1(ContractModel):
    active_existing_ids: list[Identifier]
    selected_candidate_ids: list[Identifier]
    capacity_multiplier: PositiveFloat

    @model_validator(mode="after")
    def check_ids(self) -> Self:
        checks.validate_scenario_ids(self)
        return self


class ScenarioDefinitionsV1(ContractModel):
    """Shared event settings missing from individual result frames."""

    scenario_id: Identifier
    duration_ms: PositiveInt
    flood_threshold_m: PositiveFloat
    baseline: ScenarioDefinitionV1
    with_drains: ScenarioDefinitionV1

    @model_validator(mode="after")
    def check_definitions(self) -> Self:
        checks.validate_scenario_pair(self.baseline, self.with_drains)
        return self


class RunManifestV1(ContractModel):
    case_id: Identifier
    case_sha256: Sha256
    module_version: Text
    source_revision: str | None
    python_version: Text
    dependency_versions: dict[str, Text]
    model_family: Text
    model_version: Text
    solver_id: Identifier
    solver_parameters: SolverParameters
    geometry: GridMetadataV1
    boundary_conditions: BoundaryV1
    rainfall: RainfallV1
    infiltration: InfiltrationV1
    initial_conditions: NonNegativeRaster
    numerical_settings: NumericsV1
    optimization_settings: OptimizationConfigV1
    sensitivity_settings: SensitivityConfigV1
    scenario_definitions: ScenarioDefinitionsV1
    catalog_snapshot: DrainCatalogV1
    assumptions: list[str]
    roughness_assumptions: Text
    calibration_status: Text
    validation_status: Text
    validation_datasets: list[str]
    uncertainty_notes: list[str]
    synthetic: bool
    illustrative: bool
    official_warning: Literal[False]

    @field_validator("official_warning", mode="before")
    @classmethod
    def check_boolean(cls, value: object) -> object:
        return checks.require_boolean(value)

    @field_validator("solver_parameters", mode="before")
    @classmethod
    def check_registered_parameters(
        cls, value: object, info: ValidationInfo
    ) -> SolverParametersV1:
        return _parse_solver_parameters(value, info)

    @model_validator(mode="after")
    def check_manifest(self) -> Self:
        checks.validate_manifest(self)
        return self


class FrameV1(ContractModel):
    time_ms: NonNegativeInt
    depth_m: NonNegativeRaster
    storage_m3: NonNegativeFloat
    evaluated_area_m2: PositiveFloat
    flooded_area_m2: NonNegativeFloat
    flooded_fraction: Fraction
    max_depth_m: NonNegativeFloat
    excess_volume_m3: NonNegativeFloat

    @model_validator(mode="after")
    def check_area(self) -> Self:
        if self.flooded_area_m2 > self.evaluated_area_m2:
            raise ValueError("flooded_area_m2 cannot exceed evaluated_area_m2")
        return self


class ScenarioSummaryV1(ContractModel):
    objective_m3_s: NonNegativeFloat
    peak_flooded_area_m2: NonNegativeFloat
    peak_flooded_fraction: Fraction
    peak_depth_m: NonNegativeFloat
    peak_storage_m3: NonNegativeFloat
    final_storage_m3: NonNegativeFloat
    time_of_peak_depth_ms: NonNegativeInt


class DiagnosticsV1(ContractModel):
    """Solver-reported numerical diagnostics; optional detail is explicit."""

    native_step_count: NonNegativeInt
    corrected_depth_count: NonNegativeInt
    roundoff_correction_m3: float
    warnings: list[str]


class MassBalanceRowV1(ContractModel):
    start_ms: NonNegativeInt
    end_ms: PositiveInt
    rainfall_m3: NonNegativeFloat
    delta_storage_m3: float
    infiltration_m3: NonNegativeFloat
    drainage_m3: NonNegativeFloat
    boundary_outflow_m3: NonNegativeFloat
    residual_m3: float
    allowed_residual_m3: PositiveFloat
    passed: bool
    drainage_by_id_m3: dict[Identifier, NonNegativeFloat]
    outflow_by_id_m3: dict[Identifier, NonNegativeFloat]

    @model_validator(mode="after")
    def check_row(self) -> Self:
        checks.validate_mass_row(self)
        return self


class MassBalanceLedgerV1(ContractModel):
    initial_storage_m3: NonNegativeFloat
    final_storage_m3: NonNegativeFloat
    intervals: Annotated[list[MassBalanceRowV1], Field(min_length=1)]
    cumulative: MassBalanceRowV1
    max_native_step_abs_residual_m3: NonNegativeFloat
    max_cumulative_abs_residual_m3: NonNegativeFloat
    all_checks_passed: bool

    @model_validator(mode="after")
    def check_ledger(self) -> Self:
        checks.validate_ledger(self)
        return self


class ScenarioResultV1(ScenarioDefinitionV1):
    scenario_name: ScenarioName
    frames: Annotated[list[FrameV1], Field(min_length=2)]
    ledger: MassBalanceLedgerV1
    summary: ScenarioSummaryV1
    numerical_diagnostics: DiagnosticsV1

    @model_validator(mode="after")
    def check_result(self) -> Self:
        checks.validate_scenario_result(self)
        return self


class SelectedDrainV1(ContractModel):
    drain_id: Identifier
    label: Text
    footprint: Annotated[list[FootprintCellV1], Field(min_length=1)]
    cost_paise: PositiveInt
    capacity_m3_per_s: PositiveFloat
    actual_drained_m3: NonNegativeFloat

    @model_validator(mode="after")
    def check_footprint(self) -> Self:
        checks.require_unique([cell.cell_index for cell in self.footprint], "footprint cell")
        return self


class OptimizationResultV1(ContractModel):
    algorithm: Literal["exact_enumeration", "greedy_refined"]
    optimality_proven: bool
    termination_reason: Text
    evaluations: PositiveInt
    cache_hits: NonNegativeInt
    selected_ids: list[Identifier]
    selected_drains: list[SelectedDrainV1]
    budget_paise: NonNegativeInt
    total_cost_paise: NonNegativeInt
    remaining_budget_paise: NonNegativeInt
    baseline_objective_m3_s: NonNegativeFloat
    selected_objective_m3_s: NonNegativeFloat
    objective_reduction_m3_s: float
    objective_reduction_fraction: float | None

    @model_validator(mode="after")
    def check_cost_ledger(self) -> Self:
        checks.validate_optimization_result(self)
        return self


class ComparisonResultV1(ContractModel):
    depth_reduction_m: list[Raster]
    flooded_area_reduction_m2: list[float]
    storage_reduction_m3: list[float]
    excess_volume_reduction_m3: list[float]
    peak_depth_reduction_m: float
    peak_flooded_area_reduction_m2: float
    objective_reduction_m3_s: float
    objective_reduction_fraction: float | None


class SensitivityCaseV1(ContractModel):
    multiplier: PositiveFloat
    objective_m3_s: NonNegativeFloat
    objective_reduction_m3_s: float
    peak_depth_m: NonNegativeFloat
    peak_flooded_area_m2: NonNegativeFloat
    final_storage_m3: NonNegativeFloat
    drainage_m3: NonNegativeFloat
    ledger: MassBalanceLedgerV1
    mass_balance_passed: bool

    @model_validator(mode="after")
    def check_ledger(self) -> Self:
        checks.validate_sensitivity_case(self)
        return self


class MetricBoundsV1(ContractModel):
    minimum: float
    nominal: float
    maximum: float

    @model_validator(mode="after")
    def check_bounds(self) -> Self:
        if not self.minimum <= self.nominal <= self.maximum:
            raise ValueError("sensitivity bounds require minimum <= nominal <= maximum")
        return self


class SensitivityBoundsV1(ContractModel):
    objective_m3_s: MetricBoundsV1
    objective_reduction_m3_s: MetricBoundsV1
    peak_depth_m: MetricBoundsV1
    peak_flooded_area_m2: MetricBoundsV1
    final_storage_m3: MetricBoundsV1
    drainage_m3: MetricBoundsV1


class SensitivityResultV1(ContractModel):
    selected_ids: list[Identifier]
    multipliers: list[PositiveFloat]
    selection_fixed: Literal[True]
    cases: list[SensitivityCaseV1]
    bounds: SensitivityBoundsV1

    @field_validator("selection_fixed", mode="before")
    @classmethod
    def check_boolean(cls, value: object) -> object:
        return checks.require_boolean(value)

    @model_validator(mode="after")
    def check_cases(self) -> Self:
        checks.validate_sensitivity_result(self)
        return self


class DrainageRunV1(ContractModel):
    schema_version: Literal["1.0"]
    run_id: Identifier
    manifest: RunManifestV1
    grid: GridMetadataV1
    time_ms: list[NonNegativeInt]
    baseline: ScenarioResultV1
    with_drains: ScenarioResultV1
    comparison: ComparisonResultV1
    optimization: OptimizationResultV1
    sensitivity: SensitivityResultV1
    disclaimer: Text

    @model_validator(mode="after")
    def check_synchronization(self) -> Self:
        checks.validate_run(self)
        return self
