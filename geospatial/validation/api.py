"""Unified entry point for raster, vector, and manifest validation."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .models import DatasetInfo, ValidationIssue, ValidationReport, ValidationSeverity


_SUPPORTED_INPUT_TYPES = ("raster", "vector", "manifest")


def _error_report(
    rule_id: str,
    message: str,
    *,
    details: dict[str, Any],
    data_type: str | None = None,
) -> ValidationReport:
    """Create a completed report for invalid unified-API arguments."""
    issue = ValidationIssue(
        severity=ValidationSeverity.ERROR,
        rule_id=rule_id,
        message=message,
        details=details,
    )
    return ValidationReport(
        dataset=DatasetInfo(name="validation input", data_type=data_type),
        issues=(issue,),
        validation_completed=True,
    )


def validate_dataset(
    source: str | Path | Mapping[str, Any],
    input_type: str,
    *,
    layer: str | int | None = None,
) -> ValidationReport:
    """Validate a raster, vector dataset, or already-loaded manifest.

    The input type is explicit to avoid guessing from file names or content.
    Rasterio, Fiona, and Shapely validators are imported only for their
    corresponding call, keeping optional dependencies optional at package
    import time.

    Args:
        source: A path for ``raster``/``vector`` or a mapping for ``manifest``.
        input_type: Exactly one of ``"raster"``, ``"vector"``, or
            ``"manifest"``.
        layer: Optional vector layer name or zero-based index. It is invalid
            for raster and manifest inputs.

    Returns:
        The selected validator's shared report, or a structured error report
        for unsupported input types and invalid argument combinations.
    """
    if not isinstance(input_type, str) or input_type not in _SUPPORTED_INPUT_TYPES:
        return _error_report(
            "validation.input_type.unsupported",
            "Unsupported input type; choose raster, vector, or manifest.",
            details={
                "received_type": type(input_type).__name__,
                "supported_types": list(_SUPPORTED_INPUT_TYPES),
            },
        )

    if layer is not None and input_type != "vector":
        return _error_report(
            "validation.arguments.invalid",
            "The layer argument is only valid for vector inputs.",
            details={"argument": "layer", "input_type": input_type},
            data_type=input_type,
        )

    if input_type in ("raster", "vector"):
        if not isinstance(source, (str, Path)):
            return _error_report(
                "validation.arguments.invalid",
                "Raster and vector inputs must be supplied as a string or Path.",
                details={
                    "argument": "source",
                    "input_type": input_type,
                    "received_type": type(source).__name__,
                },
                data_type=input_type,
            )
        if input_type == "raster":
            from .raster import validate_raster

            return validate_raster(source)

        if isinstance(layer, bool) or not isinstance(layer, (str, int, type(None))):
            return _error_report(
                "validation.arguments.invalid",
                "Vector layer must be a layer name, integer index, or None.",
                details={"argument": "layer", "received_type": type(layer).__name__},
                data_type="vector",
            )
        from .vector import validate_vector

        return validate_vector(source, layer=layer)

    if not isinstance(source, Mapping):
        return _error_report(
            "validation.arguments.invalid",
            "Manifest input must be a mapping loaded by the caller.",
            details={"argument": "source", "received_type": type(source).__name__},
            data_type="manifest",
        )

    from .manifest import validate_manifest

    return validate_manifest(source)
