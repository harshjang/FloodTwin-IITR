"""PR #2 verification matrix C15–C17: hand-verifiable input fixtures."""

from itertools import combinations

import pytest

from floodtwin_drainage import load_case
from floodtwin_drainage.contracts import SyntheticStorageParamsV1


def test_fixture_single_cell_inputs(fixture_dir):
    """Proves: fixture A matches the blueprint's analytical geometry and forcing.
    Does not prove: simulated water depths, mass closure or capacity sensitivity.
    """
    case = load_case(fixture_dir / "single_cell_closed.json")
    grid, scenario = case.grid, case.scenario
    assert case.source_kind == "synthetic" and case.catalog.illustrative
    assert (grid.rows, grid.cols, grid.cell_area_m2) == (1, 1, 4.0)
    assert grid.active_mask == [True]
    assert scenario.initial_depth_m == [0.0]
    assert scenario.duration_ms == 10000
    assert scenario.numerics.report_times_ms == [0, 5000, 10000]
    assert scenario.rainfall.mode == "uniform"
    interval = scenario.rainfall.intervals[0]
    assert (interval.start_ms, interval.end_ms, interval.rate_m_per_s) == (0, 10000, 0.001)
    assert scenario.infiltration.mode == "constant_capacity_by_cover"
    rate = scenario.infiltration.capacity_m_per_s_by_cover[grid.land_cover[0]]
    assert rate == 0.00025
    assert grid.permeable_fraction == [1.0]
    assert scenario.infiltration.multiplier == 1.0
    assert scenario.boundary.mode == "closed" and not scenario.boundary.outlets
    assert len(case.catalog.candidates) == 1 and not case.catalog.existing
    drain = case.catalog.candidates[0]
    assert drain.capacity_m3_per_s == 0.001
    assert drain.footprint[0].cell_index == 0
    assert drain.cost_paise <= case.optimization.budget_paise
    assert scenario.flood_threshold_m == 0.002
    assert not case.solver.parameters.transfers
    assert case.sensitivity.capacity_multipliers == [0.5, 1.0, 1.5]
    # Hand calculation from inputs, independent of any simulation.
    seconds = scenario.duration_ms / 1000
    assert grid.cell_area_m2 * interval.rate_m_per_s * seconds == pytest.approx(0.04)
    assert grid.cell_area_m2 * rate * seconds == pytest.approx(0.01)


def test_fixture_transfer_inputs(fixture_dir):
    """Proves: fixture B contains the required initial storage, links and outlet.
    Does not prove: actual transfer execution or routing realism.
    """
    case = load_case(fixture_dir / "two_cell_transfer.json")
    grid, scenario = case.grid, case.scenario
    assert (grid.rows, grid.cols, grid.cell_area_m2) == (1, 2, 1.0)
    assert grid.active_mask == [True, True]
    assert scenario.initial_depth_m == [0.08, 0.0]
    assert scenario.rainfall.intervals[0].rate_m_per_s == 0.0
    assert scenario.infiltration.mode == "disabled"
    assert scenario.duration_ms == 2000
    assert scenario.numerics.max_step_ms == 1000
    assert scenario.numerics.report_times_ms == [0, 1000, 2000]
    assert not case.catalog.existing and not case.catalog.candidates
    params = case.solver.parameters
    assert isinstance(params, SyntheticStorageParamsV1)
    assert len(params.transfers) == 1
    link = params.transfers[0]
    assert (link.from_cell, link.to_cell, link.rate_per_s) == (0, 1, 0.5)
    assert scenario.boundary.mode == "explicit_outlets"
    assert len(scenario.boundary.outlets) == 1
    outlet = scenario.boundary.outlets[0]
    assert outlet.cell_index == 1 and outlet.face == "col_plus"
    assert params.outlet_rate_per_s == {outlet.outlet_id: 0.25}
    assert grid.cell_area_m2 * sum(scenario.initial_depth_m) == pytest.approx(0.08)


def test_fixture_budget_inputs(fixture_dir):
    """Proves: fixture C has the intended mask, exact costs and feasible subsets.
    Does not prove: implemented optimizer correctness or hydraulic effectiveness.
    """
    case = load_case(fixture_dir / "budget_conflict.json")
    grid, scenario = case.grid, case.scenario
    assert (grid.rows, grid.cols, grid.cell_area_m2) == (2, 2, 1.0)
    assert grid.active_mask == [True, True, True, False]
    assert all(getattr(grid, name)[3] is None for name in (
        "elevation_m", "land_cover", "evaluation_fraction", "permeable_fraction"
    ))
    assert scenario.initial_depth_m == [0.0, 0.0, 0.0, None]
    assert scenario.rainfall.intervals[0].rate_m_per_s == 0.020
    assert scenario.duration_ms == 1000
    assert scenario.numerics.report_times_ms == [0, 1000]
    assert scenario.infiltration.mode == "disabled" and scenario.boundary.mode == "closed"
    assert scenario.flood_threshold_m == 0.004
    assert case.optimization.budget_paise == 100000
    assert not case.catalog.existing
    assert not case.catalog.conflict_pairs
    assert [
        (drain.drain_id, drain.footprint[0].cell_index, len(drain.footprint),
         drain.capacity_m3_per_s, drain.cost_paise)
        for drain in case.catalog.candidates
    ] == [
        ("A", 0, 1, 0.012, 60000),
        ("B", 1, 1, 0.009, 50000),
        ("C", 2, 1, 0.009, 50000),
    ]
    # Independent enumeration checks fixture costs only, not optimizer behavior.
    candidates = case.catalog.candidates
    feasible = {
        tuple(drain.drain_id for drain in subset)
        for size in range(len(candidates) + 1)
        for subset in combinations(candidates, size)
        if sum(drain.cost_paise for drain in subset) <= case.optimization.budget_paise
    }
    assert feasible == {(), ("A",), ("B",), ("C",), ("B", "C")}
