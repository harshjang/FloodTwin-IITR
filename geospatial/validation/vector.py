"""Read-only vector dataset validation using optional Fiona and Shapely.

The validator streams features one at a time. It records schema and aggregate
geometry findings, never feature collections or complete geometry objects.
It does not change coordinates or write to the source dataset.
"""

from __future__ import annotations

import math
from collections import Counter
from pathlib import Path
from typing import Any

from .models import (
    DatasetInfo,
    ValidationIssue,
    ValidationReport,
    ValidationSeverity,
)


_FEATURE_SAMPLE_LIMIT = 10
_NO_EXTENT_DRIVER_ERROR = "Driver was not able to calculate bounds"


def _base_dataset_info(path: str | Path) -> DatasetInfo:
    """Create dataset information available before opening a vector file."""
    vector_path = Path(path)
    try:
        size_bytes = vector_path.stat().st_size
    except OSError:
        size_bytes = None
    return DatasetInfo(
        name=vector_path.name or None,
        path=path,
        data_type="vector",
        size_bytes=size_bytes,
    )


def _error_report(
    dataset: DatasetInfo,
    rule_id: str,
    message: str,
    *,
    details: dict[str, Any] | None = None,
) -> ValidationReport:
    """Build a completed report containing one structured error."""
    issue = ValidationIssue(
        severity=ValidationSeverity.ERROR,
        rule_id=rule_id,
        message=message,
        details=details or {},
    )
    return ValidationReport(
        dataset=dataset,
        issues=(issue,),
        validation_completed=True,
    )


def _sample_feature_id(feature: Any) -> str | None:
    """Return a JSON-safe feature ID without retaining the feature object."""
    feature_id = getattr(feature, "id", None)
    if feature_id is None and hasattr(feature, "get"):
        feature_id = feature.get("id")
    return None if feature_id is None else str(feature_id)


def _append_sample(
    samples: list[Any], feature_id: str | None, *, reason: str | None = None
) -> None:
    """Append one bounded ID or invalid-geometry example."""
    if len(samples) >= _FEATURE_SAMPLE_LIMIT:
        return
    if reason is None:
        samples.append(feature_id)
    else:
        samples.append({"feature_id": feature_id, "reason": reason})


def _finding(
    severity: ValidationSeverity,
    rule_id: str,
    message: str,
    *,
    layer_name: str,
    count: int,
    samples: list[Any],
) -> ValidationIssue:
    """Build one aggregate issue with at most the configured sample count."""
    return ValidationIssue(
        severity=severity,
        rule_id=rule_id,
        message=message,
        location=f"layer:{layer_name}",
        details={
            "count": count,
            "samples": samples,
            "sample_limit": _FEATURE_SAMPLE_LIMIT,
            "samples_truncated": count > len(samples),
        },
    )


def validate_vector(
    path: str | Path,
    layer: str | int | None = None,
) -> ValidationReport:
    """Inspect a vector layer and return a structured validation report.

    Fiona and Shapely are imported only when this function is called. The data
    source is opened in read-only mode and its features are processed as a
    stream. Only counts, schema information, and bounded feature-ID examples
    are retained.

    Args:
        path: Path to a vector dataset supported by Fiona.
        layer: Layer name or zero-based layer index. If omitted, the dataset
            must contain exactly one layer.

    Returns:
        A completed report. Missing optional dependencies, layer-selection
        problems, and unreadable datasets are represented as structured errors.
    """
    base_info = _base_dataset_info(path)

    if isinstance(layer, bool):
        return _error_report(
            base_info,
            "vector.open.failed",
            "Requested vector layer index must be an integer, not a boolean.",
            details={"requested_layer_type": "bool"},
        )

    try:
        import fiona
        from fiona.crs import to_string as fiona_crs_to_string
        from fiona.errors import DriverError, FionaError
        from shapely.geometry import shape
        from shapely.validation import explain_validity
    except ImportError as exc:
        missing = exc.name or "Fiona or Shapely"
        return _error_report(
            base_info,
            "vector.dependencies.missing",
            "Vector validation requires the optional Fiona and Shapely dependencies.",
            details={"missing_dependency": missing},
        )

    try:
        layer_names = list(fiona.listlayers(path))
    except (FionaError, OSError, TypeError, ValueError) as exc:
        return _error_report(
            base_info,
            "vector.open.failed",
            "Unable to list vector layers; the file may be unreadable or unsupported.",
            details={"exception_type": type(exc).__name__},
        )

    if layer is None:
        if len(layer_names) != 1:
            if layer_names:
                message = "Dataset contains multiple layers; specify one layer to validate."
                details = {"available_layers": layer_names}
            else:
                message = "Dataset contains no readable vector layers."
                details = {"available_layers": []}
            return _error_report(
                base_info,
                "vector.open.failed",
                message,
                details=details,
            )
        selected_layer = layer_names[0]
    elif isinstance(layer, int):
        if layer < 0 or layer >= len(layer_names):
            return _error_report(
                base_info,
                "vector.open.failed",
                "Requested vector layer index does not exist.",
                details={"requested_layer": layer, "available_layers": layer_names},
            )
        selected_layer = layer_names[layer]
    elif layer in layer_names:
        selected_layer = layer
    else:
        return _error_report(
            base_info,
            "vector.open.failed",
            "Requested vector layer does not exist.",
            details={"requested_layer": layer, "available_layers": layer_names},
        )

    try:
        collection = fiona.open(path, mode="r", layer=selected_layer)
    except (FionaError, OSError, TypeError, ValueError) as exc:
        return _error_report(
            base_info,
            "vector.open.failed",
            "Unable to open the selected vector layer.",
            details={"exception_type": type(exc).__name__},
        )

    feature_count = 0
    geometry_counts = Counter(
        {"valid": 0, "null": 0, "empty": 0, "invalid": 0, "unreadable": 0}
    )
    observed_geometry_types: Counter[str] = Counter()
    samples: dict[str, list[Any]] = {
        "null": [],
        "empty": [],
        "invalid": [],
        "unreadable": [],
    }
    scan_error: Exception | None = None

    try:
        with collection as source:
            driver = source.driver
            layer_name = source.name or selected_layer
            schema = source.schema
            declared_geometry_type = schema.get("geometry")
            properties = schema.get("properties") or {}
            attribute_schema = [
                {"name": str(field_name), "type": str(field_type)}
                for field_name, field_type in properties.items()
            ]

            crs_wkt = source.crs_wkt
            if crs_wkt:
                crs = str(crs_wkt)
            elif source.crs:
                crs = str(fiona_crs_to_string(source.crs))
            else:
                crs = None

            try:
                for feature in source:
                    feature_count += 1
                    feature_id = _sample_feature_id(feature)
                    raw_geometry = feature.get("geometry")

                    if raw_geometry is None:
                        geometry_counts["null"] += 1
                        _append_sample(samples["null"], feature_id)
                        continue

                    try:
                        geometry = shape(raw_geometry)
                        geometry_type = str(geometry.geom_type)
                        observed_geometry_types[geometry_type] += 1
                        if geometry.is_empty:
                            geometry_counts["empty"] += 1
                            _append_sample(samples["empty"], feature_id)
                        elif not geometry.is_valid:
                            geometry_counts["invalid"] += 1
                            _append_sample(
                                samples["invalid"],
                                feature_id,
                                reason=str(explain_validity(geometry)),
                            )
                        else:
                            geometry_counts["valid"] += 1
                    except Exception:
                        geometry_counts["unreadable"] += 1
                        _append_sample(samples["unreadable"], feature_id)
            except (FionaError, OSError, TypeError, ValueError) as exc:
                scan_error = exc

            try:
                raw_bounds = tuple(float(value) for value in source.bounds)
            except DriverError as exc:
                # Fiona 1.10.1 uses this exact message when there are no
                # geometries from which to calculate an extent. DriverError
                # has no structured error code, so require both that known
                # message and a layer with no geometries before using None.
                no_geometries = (
                    feature_count == 0
                    or geometry_counts["null"] == feature_count
                )
                if no_geometries and exc.args == (_NO_EXTENT_DRIVER_ERROR,):
                    raw_bounds = ()
                else:
                    raise
            bounds = (
                raw_bounds
                if len(raw_bounds) == 4
                and all(math.isfinite(value) for value in raw_bounds)
                else None
            )

    except (FionaError, OSError, TypeError, ValueError) as exc:
        return _error_report(
            base_info,
            "vector.open.failed",
            "Unable to read metadata from the selected vector layer.",
            details={"exception_type": type(exc).__name__},
        )

    metadata = {
        "vector": {
            "layer_name": str(layer_name),
            "feature_count": feature_count,
            "feature_scan_complete": scan_error is None,
            "declared_geometry_type": declared_geometry_type,
            "observed_geometry_types": dict(sorted(observed_geometry_types.items())),
            "attribute_schema": attribute_schema,
            "geometry_counts": dict(geometry_counts),
        }
    }
    dataset_info = DatasetInfo(
        name=base_info.name,
        path=path,
        data_type="vector",
        format=driver,
        size_bytes=base_info.size_bytes,
        crs=crs,
        bounds=bounds,
        metadata=metadata,
    )

    issues: list[ValidationIssue] = []
    if crs is None:
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                rule_id="vector.crs.missing",
                message="Vector layer has no declared coordinate reference system.",
                location=f"layer:{layer_name}",
            )
        )

    if (
        declared_geometry_type is None
        or not str(declared_geometry_type).strip()
        or str(declared_geometry_type).lower() == "none"
    ):
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                rule_id="vector.geometry.schema.missing",
                message="Vector layer schema does not declare a geometry type.",
                location=f"layer:{layer_name}",
            )
        )

    if feature_count == 0 and scan_error is None:
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.INFO,
                rule_id="vector.layer.empty",
                message="Vector layer contains no features.",
                location=f"layer:{layer_name}",
            )
        )

    issue_definitions = (
        (
            "null",
            ValidationSeverity.WARNING,
            "vector.geometry.null",
            "Vector features have no geometry.",
        ),
        (
            "empty",
            ValidationSeverity.WARNING,
            "vector.geometry.empty",
            "Vector features have empty geometries.",
        ),
        (
            "invalid",
            ValidationSeverity.ERROR,
            "vector.geometry.invalid",
            "Vector features have geometries that fail validity checks.",
        ),
        (
            "unreadable",
            ValidationSeverity.ERROR,
            "vector.geometry.unreadable",
            "Vector feature geometries could not be interpreted.",
        ),
    )
    for key, severity, rule_id, message in issue_definitions:
        count = geometry_counts[key]
        if count:
            issues.append(
                _finding(
                    severity,
                    rule_id,
                    message,
                    layer_name=str(layer_name),
                    count=count,
                    samples=samples[key],
                )
            )

    if scan_error is not None:
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                rule_id="vector.open.failed",
                message="Vector feature scan stopped because the layer could not be read.",
                location=f"layer:{layer_name}",
                details={"exception_type": type(scan_error).__name__},
            )
        )

    return ValidationReport(
        dataset=dataset_info,
        issues=tuple(issues),
        validation_completed=True,
    )
