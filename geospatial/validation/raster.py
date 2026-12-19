"""Read-only raster metadata validation using Rasterio.

Validation is metadata-only: raster bands are not read, and the source file is
never reprojected, resampled, repaired, or written. Missing project-specific
expectations (such as a target CRS or pixel size) are deliberately not assumed.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import rasterio
from rasterio.errors import RasterioError

from .models import (
    DatasetInfo,
    ValidationIssue,
    ValidationReport,
    ValidationSeverity,
)


def _json_number(value: float | int | None) -> float | int | str | None:
    """Return a JSON-safe number, naming non-finite values as strings."""
    if value is None:
        return None
    if isinstance(value, float) and not math.isfinite(value):
        if math.isnan(value):
            return "NaN"
        return "Infinity" if value > 0 else "-Infinity"
    return value


def _valid_bounds(bounds: tuple[float, float, float, float]) -> bool:
    """Check that bounds are finite and have non-zero width and height."""
    left, bottom, right, top = bounds
    return (
        all(math.isfinite(value) for value in bounds)
        and left < right
        and bottom < top
    )


def _bounds_from_transform(
    coefficients: dict[str, float], width: int, height: int
) -> tuple[float, float, float, float]:
    """Calculate axis-aligned bounds from all four affine-transformed corners.

    The explicit affine equations support rotated and sheared grids without
    relying on Rasterio's bounds helper, which may use Affine's deprecated
    ``*`` matrix-multiplication operator in some dependency combinations.
    """
    a, b, c = coefficients["a"], coefficients["b"], coefficients["c"]
    d, e, f = coefficients["d"], coefficients["e"], coefficients["f"]
    corners = tuple(
        (a * column + b * row + c, d * column + e * row + f)
        for column, row in ((0, 0), (width, 0), (0, height), (width, height))
    )
    xs = tuple(point[0] for point in corners)
    ys = tuple(point[1] for point in corners)
    return min(xs), min(ys), max(xs), max(ys)


def validate_raster(path: str | Path) -> ValidationReport:
    """Inspect a raster and return a structured validation report.

    The dataset is opened in read-only mode. No pixel values are scanned.
    Absolute path redaction is handled by :class:`DatasetInfo` during report
    serialization.

    Args:
        path: Path to a raster file readable by Rasterio.

    Returns:
        A completed report containing raster metadata and any findings.
        Unreadable or unsupported files return an error report rather than
        raising a Rasterio open error.
    """
    raster_path = Path(path)
    try:
        size_bytes = raster_path.stat().st_size
    except OSError:
        size_bytes = None

    base_info = DatasetInfo(
        name=raster_path.name or None,
        path=path,
        data_type="raster",
        size_bytes=size_bytes,
    )

    try:
        with rasterio.open(path, mode="r") as dataset:
            width = int(dataset.width)
            height = int(dataset.height)
            band_count = int(dataset.count)
            transform = dataset.transform
            coefficients = {
                "a": float(transform.a),
                "b": float(transform.b),
                "c": float(transform.c),
                "d": float(transform.d),
                "e": float(transform.e),
                "f": float(transform.f),
            }
            finite_transform = all(math.isfinite(v) for v in coefficients.values())
            determinant = (
                coefficients["a"] * coefficients["e"]
                - coefficients["b"] * coefficients["d"]
                if finite_transform
                else math.nan
            )
            transform_is_singular = finite_transform and (
                not math.isfinite(determinant) or determinant == 0.0
            )

            if finite_transform:
                column_size = math.hypot(coefficients["a"], coefficients["d"])
                row_size = math.hypot(coefficients["b"], coefficients["e"])
                resolution: list[float | str | None] | None = [
                    _json_number(column_size),
                    _json_number(row_size),
                ]
                resolution_valid = (
                    math.isfinite(column_size)
                    and math.isfinite(row_size)
                    and column_size > 0.0
                    and row_size > 0.0
                )
            else:
                resolution = None
                resolution_valid = False

            raster_bounds = _bounds_from_transform(coefficients, width, height)
            bounds_valid = _valid_bounds(raster_bounds)
            safe_bounds = raster_bounds if bounds_valid else None

            crs = dataset.crs.to_string() if dataset.crs else None
            nodata_values = tuple(dataset.nodatavals)
            band_metadata: list[dict[str, Any]] = []
            for band_index in range(band_count):
                nodata = nodata_values[band_index] if band_index < len(nodata_values) else None
                flags = dataset.mask_flag_enums[band_index]
                band_metadata.append(
                    {
                        "band": band_index + 1,
                        "dtype": dataset.dtypes[band_index],
                        "nodata": _json_number(float(nodata)) if nodata is not None else None,
                        "mask_flags": sorted(flag.name for flag in flags),
                    }
                )

            metadata = {
                "raster": {
                    "dimensions": {
                        "width": width,
                        "height": height,
                        "band_count": band_count,
                    },
                    "resolution": resolution,
                    "transform": {
                        key: _json_number(value)
                        for key, value in coefficients.items()
                    },
                    "bands": band_metadata,
                }
            }
            info = DatasetInfo(
                name=raster_path.name or None,
                path=path,
                data_type="raster",
                format=dataset.driver,
                size_bytes=size_bytes,
                crs=crs,
                bounds=safe_bounds,
                metadata=metadata,
            )

    except (RasterioError, OSError, ValueError) as exc:
        issue = ValidationIssue(
            severity=ValidationSeverity.ERROR,
            rule_id="raster.open.failed",
            message="Unable to open raster; the file may be unreadable or unsupported.",
            details={"exception_type": type(exc).__name__},
        )
        return ValidationReport(
            dataset=base_info,
            issues=(issue,),
            validation_completed=True,
        )

    issues: list[ValidationIssue] = []

    if width <= 0 or height <= 0:
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                rule_id="raster.dimensions.invalid",
                message="Raster width and height must both be greater than zero.",
                details={"width": width, "height": height},
            )
        )
    if band_count <= 0:
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                rule_id="raster.band_count.invalid",
                message="Raster must contain at least one band.",
                details={"band_count": band_count},
            )
        )
    if crs is None:
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                rule_id="raster.crs.missing",
                message="Raster has no declared coordinate reference system.",
            )
        )
    if not finite_transform:
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                rule_id="raster.transform.non_finite",
                message="Raster affine transform contains non-finite coefficients.",
                details={"transform": metadata["raster"]["transform"]},
            )
        )
    elif transform_is_singular:
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                rule_id="raster.transform.singular",
                message="Raster affine transform is singular and has no invertible grid.",
                details={"determinant": _json_number(determinant)},
            )
        )
    if resolution is not None and not resolution_valid:
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                rule_id="raster.resolution.invalid",
                message="Raster pixel resolution must be finite and greater than zero.",
                details={"resolution": resolution},
            )
        )
    if not bounds_valid:
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                rule_id="raster.bounds.invalid",
                message="Raster bounds must be finite and have positive width and height.",
            )
        )

    for band in band_metadata:
        if band["nodata"] is None:
            issues.append(
                ValidationIssue(
                    severity=ValidationSeverity.INFO,
                    rule_id="raster.nodata.missing",
                    message="Raster band has no numeric NoData declaration.",
                    location=f"band:{band['band']}",
                )
            )

    return ValidationReport(
        dataset=info,
        issues=tuple(issues),
        validation_completed=True,
    )
