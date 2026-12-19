"""Validation for dataset manifest metadata and its documented structure.

This module accepts an already-loaded mapping, so YAML parsing remains the
caller's responsibility and does not add a runtime dependency. It checks
manifest completeness and consistency only against the repository's documented
template; it does not repeat raster or vector dataset validation.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from .models import (
    DatasetInfo,
    ValidationIssue,
    ValidationReport,
    ValidationSeverity,
)


_REQUIRED_FIELDS = (
    "name",
    "publisher_or_custodian",
    "source_url",
    "accessed_on",
    "licence",
    "terms_of_use",
    "attribution",
    "redistribution_allowed",
    "geographic_coverage",
    "temporal_coverage",
    "spatial_resolution",
    "temporal_resolution",
    "horizontal_crs",
    "units",
    "no_data_convention",
    "processing_history",
    "known_limitations",
    "intended_use",
)
_LIST_FIELDS = ("processing_history", "known_limitations")
_DATE_FIELDS = ("accessed_on", "published_or_updated_on")
_PLACEHOLDER_VALUES = {"unknown", "null", "todo", "tbd", "yyyy-mm-dd"}
_SHA256_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")


def _is_placeholder(value: Any) -> bool:
    """Identify explicit template/example values, not ordinary prose."""
    if not isinstance(value, str):
        return False
    normalized = value.strip().casefold()
    return (
        normalized in _PLACEHOLDER_VALUES
        or normalized.startswith("replace with ")
        or normalized.startswith("example-")
    )


def _has_value(value: Any) -> bool:
    """Return whether an optional manifest value is meaningfully supplied."""
    return (
        value is not None
        and not (isinstance(value, str) and not value.strip())
        and not _is_placeholder(value)
    )


def _is_valid_date(value: Any) -> bool:
    """Accept ISO calendar dates and date objects returned by YAML loaders."""
    if isinstance(value, datetime):
        return False
    if isinstance(value, date):
        return True
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _manifest_dataset_info(manifest: Mapping[str, Any]) -> DatasetInfo:
    """Build safe identifying information without copying arbitrary metadata."""
    raw_id = manifest.get("dataset_id")
    raw_name = manifest.get("name")
    dataset_id = raw_id.strip() if isinstance(raw_id, str) and raw_id.strip() else None
    name = raw_name.strip() if isinstance(raw_name, str) and raw_name.strip() else None
    return DatasetInfo(
        dataset_id=dataset_id,
        name=name or dataset_id or "dataset manifest",
        data_type="manifest",
        format="mapping",
    )


def validate_manifest(manifest: Mapping[str, Any]) -> ValidationReport:
    """Validate manifest completeness and documented field consistency.

    The caller supplies a mapping, typically obtained by parsing
    ``data/manifests/dataset-template.yml`` with its chosen YAML library.
    Required metadata fields documented in ``data/README.md`` produce
    warnings when missing, blank, or still set to a template placeholder.
    Malformed dates, checksum values, and list fields produce errors.

    No CRS, resolution, licence, or project-specific dataset value is assumed.
    Optional ``vertical_datum``, ``version``/publication date, and checksum are
    not required; a checksum is syntax-checked when supplied. Unknown fields
    are retained as a forward-compatible part of the input and ignored here.

    Args:
        manifest: A YAML-loaded or otherwise constructed string-keyed mapping.

    Returns:
        A completed shared validation report. The report stores only safe
        identifying fields and a summary of field names, not arbitrary values.
    """
    if not isinstance(manifest, Mapping):
        dataset = DatasetInfo(
            name="dataset manifest",
            data_type="manifest",
            format="mapping",
        )
        issue = ValidationIssue(
            severity=ValidationSeverity.ERROR,
            rule_id="manifest.structure.invalid",
            message="Dataset manifest must be a mapping of field names to values.",
            details={"received_type": type(manifest).__name__},
        )
        return ValidationReport(dataset=dataset, issues=(issue,), validation_completed=True)

    dataset = _manifest_dataset_info(manifest)
    issues: list[ValidationIssue] = []

    for key in manifest:
        if not isinstance(key, str):
            issues.append(
                ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    rule_id="manifest.structure.invalid",
                    message="Manifest field names must be strings.",
                    details={"field_type": type(key).__name__},
                )
            )

    for field_name in _REQUIRED_FIELDS:
        value = manifest.get(field_name)
        missing = (
            field_name not in manifest
            or value is None
            or (isinstance(value, str) and not value.strip())
            or _is_placeholder(value)
            or (field_name in _LIST_FIELDS and isinstance(value, list) and not value)
        )
        if field_name == "redistribution_allowed" and isinstance(value, str):
            missing = missing or value.strip().casefold() == "unknown"
        if missing:
            issues.append(
                ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    rule_id="manifest.field.incomplete",
                    message="Required dataset metadata is missing or still a template value.",
                    location=f"field:{field_name}",
                    details={"field": field_name},
                )
            )

    # The template's example identifier is optional in principle, but a
    # copied example value should not be mistaken for a real dataset ID.
    if _is_placeholder(manifest.get("dataset_id")):
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                rule_id="manifest.field.incomplete",
                message="Replace the example dataset identifier with a real identifier or omit it.",
                location="field:dataset_id",
                details={"field": "dataset_id"},
            )
        )

    if not any(
        _has_value(manifest.get(field_name))
        for field_name in ("version", "published_or_updated_on")
    ):
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                rule_id="manifest.field.incomplete",
                message="Record a dataset version or publication/update date.",
                location="field:version|published_or_updated_on",
                details={"fields": ["version", "published_or_updated_on"]},
            )
        )

    for field_name in _DATE_FIELDS:
        value = manifest.get(field_name)
        if value is not None and not _is_placeholder(value) and not _is_valid_date(value):
            issues.append(
                ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    rule_id="manifest.field.invalid",
                    message="Manifest date must use a valid YYYY-MM-DD calendar date.",
                    location=f"field:{field_name}",
                    details={"field": field_name},
                )
            )

    for field_name in _LIST_FIELDS:
        value = manifest.get(field_name)
        if value is not None and not isinstance(value, list):
            issues.append(
                ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    rule_id="manifest.field.invalid",
                    message="Manifest field must be a list, as defined by the template.",
                    location=f"field:{field_name}",
                    details={"field": field_name, "expected_type": "list"},
                )
            )

    checksum = manifest.get("checksum_sha256")
    if checksum is not None and _is_placeholder(checksum):
        issues.append(
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                rule_id="manifest.field.incomplete",
                message="Replace the checksum placeholder or omit the optional checksum.",
                location="field:checksum_sha256",
                details={"field": "checksum_sha256"},
            )
        )
    elif checksum is not None:
        if not isinstance(checksum, str) or not _SHA256_PATTERN.fullmatch(checksum):
            issues.append(
                ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    rule_id="manifest.field.invalid",
                    message="checksum_sha256 must contain exactly 64 hexadecimal characters.",
                    location="field:checksum_sha256",
                    details={"field": "checksum_sha256", "expected_format": "SHA-256 hex"},
                )
            )

    checked_fields = sorted(
        field for field in manifest if isinstance(field, str)
    )
    metadata = {
        "manifest": {
            "fields_present": checked_fields,
            "required_field_count": len(_REQUIRED_FIELDS),
        }
    }
    dataset = DatasetInfo(
        dataset_id=dataset.dataset_id,
        name=dataset.name,
        data_type=dataset.data_type,
        format=dataset.format,
        metadata=metadata,
    )
    return ValidationReport(
        dataset=dataset,
        issues=tuple(issues),
        validation_completed=True,
    )
