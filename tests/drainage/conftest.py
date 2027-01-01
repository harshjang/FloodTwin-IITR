"""Fresh JSON payloads for contract tests; no external data or solver."""

import json
from pathlib import Path

import pytest

FIXTURE_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixture_dir() -> Path:
    return FIXTURE_DIR


@pytest.fixture
def case_data() -> dict:
    return json.loads((FIXTURE_DIR / "budget_conflict.json").read_text(encoding="utf-8"))


@pytest.fixture
def single_data() -> dict:
    return json.loads((FIXTURE_DIR / "single_cell_closed.json").read_text(encoding="utf-8"))


@pytest.fixture
def transfer_data() -> dict:
    return json.loads((FIXTURE_DIR / "two_cell_transfer.json").read_text(encoding="utf-8"))
