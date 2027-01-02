"""Structural interfaces for future scenario execution.

Frozen dataclass envelopes describe one independent solve. The evaluator owns
detached validated input snapshots; adapters must treat those inputs and
published step arrays as read-only. No hydraulic or optimizer implementation
is included here.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

import numpy as np
from numpy.typing import NDArray

from .contracts import (
    ComparisonResultV1,
    DrainageCaseV1,
    MassBalanceLedgerV1,
    OptimizationResultV1,
    ScenarioResultV1,
    ScenarioSummaryV1,
    ScenarioV1,
    SolverConfigV1,
    TerrainGridV1,
)

FloatArray = NDArray[np.float64]
OutputMode = Literal["summary", "full"]


@dataclass(frozen=True, slots=True)
class HydraulicRequest:
    """Shared grid, initial conditions, forcing, boundaries and solver settings."""

    grid: TerrainGridV1
    scenario: ScenarioV1
    solver: SolverConfigV1


@dataclass(frozen=True, slots=True)
class DrainageWithdrawal:
    """Actual cellwise external withdrawal and the corresponding per-drain ledger."""

    withdrawn_m3: FloatArray
    drainage_by_id_m3: dict[str, float]


@dataclass(frozen=True, slots=True)
class HydraulicStep:
    """One native step, including actual flux volumes and end-of-step depths.

    Depth is a flat float64 array aligned to the request grid; inactive positions
    use zero internally and are converted to null at the serialization boundary.
    The solver must apply withdrawal exactly once and report actual volumes.
    """

    start_ms: int
    end_ms: int
    depth_m: FloatArray
    rainfall_m3: float
    infiltration_m3: float
    drainage_by_id_m3: dict[str, float]
    outflow_by_id_m3: dict[str, float]
    roundoff_correction_m3: float = 0.0
    corrected_depth_count: int = 0
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Evaluation:
    """Summary retained for trials, with frames only in full-output mode."""

    summary: ScenarioSummaryV1
    ledger: MassBalanceLedgerV1
    result: ScenarioResultV1 | None


class DrainageSink(Protocol):
    def withdraw(self, available_m3: FloatArray, dt_s: float) -> DrainageWithdrawal:
        """Return nonnegative withdrawals bounded by availability and installed capacity."""
        ...


class HydraulicSolver(Protocol):
    def solve(self, request: HydraulicRequest, sink: DrainageSink) -> Iterator[HydraulicStep]:
        """Yield independent, auditable native steps on the declared event clock."""
        ...


class ScenarioEvaluator(Protocol):
    def evaluate(
        self,
        selected_ids: Sequence[str],
        multiplier: float,
        output_mode: OutputMode,
    ) -> Evaluation:
        """Evaluate one validated scenario and enforce numerical acceptance criteria."""
        ...


class PlacementOptimizer(Protocol):
    def optimize(
        self, problem: DrainageCaseV1, evaluator: ScenarioEvaluator
    ) -> OptimizationResultV1:
        """Choose a feasible intervention without depending on a hydraulic model."""
        ...


class ScenarioComparator(Protocol):
    def compare(
        self, baseline: ScenarioResultV1, with_drains: ScenarioResultV1
    ) -> ComparisonResultV1:
        """Compare two compatible, synchronized scenarios."""
        ...
