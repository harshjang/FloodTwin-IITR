"""Planar road exposure for synthetic scenario analysis."""

from dataclasses import dataclass
from math import isfinite
from typing import Iterable, Literal

from pyproj import CRS
from pyproj.exceptions import CRSError
from shapely import get_coordinate_dimension, get_coordinates, union_all
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Polygon


@dataclass(frozen=True)
class Exposure:
    total_m: float
    exposed_m: float
    percent: float
    boundary_m: float
    contact: Literal["none", "point", "boundary", "interior"]


def _metric_crs(value):
    try:
        crs = CRS.from_user_input(value)
    except CRSError as error:
        raise ValueError("A valid projected CRS is required") from error
    if (not crs.is_projected or len(crs.axis_info) != 2
            or any(axis.unit_name != "metre" for axis in crs.axis_info)):
        raise ValueError("Both CRS axes must be projected in metres")
    return crs


def _validate(geometry, types, label):
    if not isinstance(geometry, types) or geometry.is_empty:
        raise ValueError(f"Expected nonempty {label} geometry")
    if get_coordinate_dimension(geometry) != 2 or not all(
        isfinite(v) for point in get_coordinates(geometry) for v in point
    ):
        raise ValueError(f"{label} requires finite XY coordinates")
    if not geometry.is_valid:
        raise ValueError(f"Invalid {label} geometry")


def measure_exposure(
    road: LineString | MultiLineString,
    floods: Iterable[Polygon | MultiPolygon],
    *,
    road_crs: str,
    flood_crs: str,
) -> Exposure:
    """Measure one road against a single scenario. Inputs must already be projected."""
    if _metric_crs(road_crs) != _metric_crs(flood_crs):
        raise ValueError("Road and flood CRS must match")

    _validate(road, (LineString, MultiLineString), "road")
    total = road.length
    if not road.is_simple or not isfinite(total) or total <= 0:
        raise ValueError("Road must be simple with positive finite length")

    polygons = list(floods)
    for polygon in polygons:
        _validate(polygon, (Polygon, MultiPolygon), "flood")
    if not polygons:
        return Exposure(total, 0.0, 0.0, 0.0, "none")

    # Dissolve shared edges and overlaps before classifying boundary runs.
    area = union_all(polygons)
    overlap = road.intersection(area)
    if overlap.is_empty:
        return Exposure(total, 0.0, 0.0, 0.0, "none")

    boundary = area.boundary
    boundary_m = overlap.intersection(boundary).length
    exposed = min(total, overlap.difference(boundary).length)
    if exposed > 0:
        contact = "interior"
    elif boundary_m > 0:
        contact = "boundary"
    else:
        contact = "point"
    return Exposure(total, exposed, 100 * (exposed / total), boundary_m, contact)
