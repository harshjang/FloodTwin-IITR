"""Hydrological DEM conditioning via Barnes et al. (2014) Priority-Flood."""

from __future__ import annotations

import heapq
from typing import Tuple

import numpy as np


def fill_depressions_priority_flood(
    dem: np.ndarray,
    epsilon: float = 1e-4,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Fill artificial pits/depressions in a DEM using the Priority-Flood algorithm
    so D8 flow routing has continuous drainage paths to the grid boundary.

    Parameters
    ----------
    dem : np.ndarray
        2D elevation array (float).
    epsilon : float, default 1e-4
        Tiny elevation increment applied to filled cells to prevent flat loops.

    Returns
    -------
    filled_dem : np.ndarray
        Hydrologically conditioned DEM.
    fill_depth : np.ndarray
        Difference (filled_dem - dem) showing where depressions were filled (m).
    """
    rows, cols = dem.shape
    filled = dem.astype(np.float64, copy=True)
    closed = np.zeros((rows, cols), dtype=bool)
    heap: list[Tuple[float, int, int]] = []

    # Seed priority queue with all boundary cells (natural grid outlets)
    for r in range(rows):
        for c in (0, cols - 1):
            if not closed[r, c]:
                closed[r, c] = True
                heapq.heappush(heap, (float(filled[r, c]), r, c))
    for c in range(1, cols - 1):
        for r in (0, rows - 1):
            if not closed[r, c]:
                closed[r, c] = True
                heapq.heappush(heap, (float(filled[r, c]), r, c))

    neighbors = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

    while heap:
        elev, r, c = heapq.heappop(heap)
        for dr, dc in neighbors:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and not closed[nr, nc]:
                closed[nr, nc] = True
                if filled[nr, nc] <= elev:
                    filled[nr, nc] = elev + epsilon
                heapq.heappush(heap, (float(filled[nr, nc]), nr, nc))

    fill_depth = np.maximum(0.0, filled - dem)
    return filled, fill_depth
