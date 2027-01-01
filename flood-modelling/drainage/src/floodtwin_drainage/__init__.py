"""FloodTwin-IITR drainage contracts, synthetic fixtures and adapter interfaces."""

from .contracts import DrainageCaseV1, DrainageRunV1
from .validation import (
    affine_cell_area_m2,
    affine_cell_center,
    canonical_case_sha256,
    load_case,
    mm_per_hr_to_m_per_s,
)

__version__ = "1.0.0"

__all__ = [
    "DrainageCaseV1",
    "DrainageRunV1",
    "affine_cell_area_m2",
    "affine_cell_center",
    "canonical_case_sha256",
    "load_case",
    "mm_per_hr_to_m_per_s",
]
