"""Immutable, dependency-free data models for validation results.

Python 3.10 or later is a provisional project assumption because this module
uses modern union type annotations. Callers are responsible for removing
sensitive values from arbitrary metadata; only the dedicated dataset path
field is redacted automatically.

Metadata and issue details should contain JSON-compatible values (strings,
numbers, booleans, ``None``, lists, and string-keyed dictionaries). Calling
``to_json()`` reports unsupported values with a clear ``TypeError``.

Example:
    >>> dataset = DatasetInfo(name="elevation", path="C:/private/dem.tif")
    >>> report = ValidationReport(dataset=dataset, validation_completed=True)
    >>> report.status
    <ValidationStatus.PASSED: 'passed'>
    >>> report.to_dict()["dataset"]["path"]
    'dem.tif'
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path, PurePosixPath, PureWindowsPath
from types import MappingProxyType
from typing import Any, Mapping


SCHEMA_VERSION = "1.0"


def _freeze_json_value(value: Any, *, context: str) -> Any:
    """Copy supported containers into read-only forms without coercion.

    Primitive values are retained as supplied. JSON compatibility is checked
    when serializing so errors can identify the report field that failed.
    """
    if isinstance(value, Mapping):
        copied: dict[Any, Any] = {}
        for key, item in value.items():
            copied[key] = _freeze_json_value(item, context=f"{context}[{key!r}]")
        return MappingProxyType(copied)
    if isinstance(value, (list, tuple)):
        return tuple(
            _freeze_json_value(item, context=f"{context}[{index}]")
            for index, item in enumerate(value)
        )
    if isinstance(value, (set, frozenset)):
        raise TypeError(f"{context} contains a set, which is not JSON-compatible")
    return value


def _to_json_compatible(value: Any, *, context: str) -> Any:
    """Convert model containers to JSON containers and reject unsupported data."""
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, Mapping):
        converted: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError(
                    f"{context} contains non-string mapping key {key!r}; "
                    "JSON object keys must be strings"
                )
            converted[key] = _to_json_compatible(item, context=f"{context}.{key}")
        return converted
    if isinstance(value, (list, tuple)):
        return [
            _to_json_compatible(item, context=f"{context}[{index}]")
            for index, item in enumerate(value)
        ]
    if value is None or isinstance(value, (str, int, float, bool)):
        if isinstance(value, float) and not math.isfinite(value):
            raise TypeError(f"{context} contains a non-finite float: {value!r}")
        return value
    raise TypeError(
        f"{context} contains unsupported value of type "
        f"{type(value).__name__}; convert it to a JSON-compatible value first"
    )


@dataclass(frozen=True)
class DatasetInfo:
    """Descriptive information about a dataset being validated.

    ``path`` may be absolute internally, but reports serialize only its
    basename by default to avoid disclosing local directory structure.
    """

    dataset_id: str | None = None
    name: str | None = None
    path: str | Path | None = None
    data_type: str | None = None
    format: str | None = None
    size_bytes: int | None = None
    crs: str | None = None
    bounds: tuple[float, float, float, float] | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Defensively copy nested metadata to prevent accidental mutation."""
        if self.bounds is not None:
            object.__setattr__(self, "bounds", tuple(self.bounds))
            if len(self.bounds) != 4:
                raise ValueError("bounds must contain exactly four values")
        object.__setattr__(
            self,
            "metadata",
            _freeze_json_value(self.metadata, context="dataset.metadata"),
        )

    def to_dict(self, *, include_absolute_path: bool = False) -> dict[str, Any]:
        """Return a JSON-compatible mapping, hiding absolute paths by default.

        Relative paths are retained. An absolute path is reduced to its
        basename unless ``include_absolute_path`` is explicitly enabled.
        """
        path_value: str | None
        if self.path is None:
            path_value = None
        else:
            raw_path = str(self.path)
            windows_path = PureWindowsPath(raw_path)
            posix_path = PurePosixPath(raw_path)
            is_absolute = windows_path.is_absolute() or posix_path.is_absolute()
            if include_absolute_path or not is_absolute:
                path_value = raw_path
            elif windows_path.is_absolute():
                path_value = windows_path.name
            else:
                path_value = posix_path.name

        return _to_json_compatible(
            {
                "dataset_id": self.dataset_id,
                "name": self.name,
                "path": path_value,
                "data_type": self.data_type,
                "format": self.format,
                "size_bytes": self.size_bytes,
                "crs": self.crs,
                "bounds": self.bounds,
                "metadata": self.metadata,
            },
            context="dataset",
        )


class ValidationSeverity(str, Enum):
    """Severity assigned to a validation finding."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ValidationStatus(str, Enum):
    """Overall report status derived from its validation issues."""

    PASSED = "passed"
    WARNING = "warning"
    ERROR = "error"
    NOT_RUN = "not_run"


@dataclass(frozen=True)
class ValidationIssue:
    """One finding from a validation rule.

    ``rule_id`` should remain stable across releases so other FloodTwin
    components can consume reports programmatically.
    """

    severity: ValidationSeverity
    rule_id: str
    message: str
    location: str | None = None
    details: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Normalize severity and make nested details read-only."""
        if not isinstance(self.severity, ValidationSeverity):
            object.__setattr__(self, "severity", ValidationSeverity(self.severity))
        object.__setattr__(
            self,
            "details",
            _freeze_json_value(self.details, context="issue.details"),
        )

    def to_dict(self) -> dict[str, Any]:
        """Return this issue as a JSON-compatible mapping."""
        return _to_json_compatible(
            {
                "severity": self.severity,
                "rule_id": self.rule_id,
                "message": self.message,
                "location": self.location,
                "details": self.details,
            },
            context="issue",
        )


@dataclass(frozen=True)
class ValidationReport:
    """Dataset information and findings in the shared report format.

    Status and severity counts are computed from ``issues`` so they cannot
    become inconsistent with the findings. ``schema_version`` is provisional.
    """

    dataset: DatasetInfo
    issues: tuple[ValidationIssue, ...] = ()
    schema_version: str = SCHEMA_VERSION
    validation_completed: bool = False

    def __post_init__(self) -> None:
        """Copy issues into an immutable tuple."""
        object.__setattr__(self, "issues", tuple(self.issues))

    @property
    def status(self) -> ValidationStatus:
        """Return status using error, warning, completion, then passed precedence."""
        if any(issue.severity is ValidationSeverity.ERROR for issue in self.issues):
            return ValidationStatus.ERROR
        if any(issue.severity is ValidationSeverity.WARNING for issue in self.issues):
            return ValidationStatus.WARNING
        if not self.validation_completed:
            return ValidationStatus.NOT_RUN
        return ValidationStatus.PASSED

    @property
    def summary(self) -> dict[str, Any]:
        """Return overall status and issue counts; successful checks are not counted."""
        return {
            "status": self.status.value,
            "error_count": sum(
                issue.severity is ValidationSeverity.ERROR for issue in self.issues
            ),
            "warning_count": sum(
                issue.severity is ValidationSeverity.WARNING for issue in self.issues
            ),
            "info_count": sum(
                issue.severity is ValidationSeverity.INFO for issue in self.issues
            ),
        }

    def to_dict(self, *, include_absolute_path: bool = False) -> dict[str, Any]:
        """Return the complete report as JSON-compatible built-in values."""
        return {
            "schema_version": self.schema_version,
            "validation_completed": self.validation_completed,
            "dataset": self.dataset.to_dict(
                include_absolute_path=include_absolute_path
            ),
            "summary": self.summary,
            "issues": [issue.to_dict() for issue in self.issues],
        }

    def to_json(
        self,
        *,
        indent: int | None = 2,
        include_absolute_path: bool = False,
    ) -> str:
        """Serialize the report to JSON.

        Unsupported metadata values raise ``TypeError`` with the field path,
        instead of being silently stringified or omitted.
        """
        data = self.to_dict(include_absolute_path=include_absolute_path)
        try:
            return json.dumps(data, indent=indent, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise TypeError(f"Could not serialize validation report: {exc}") from exc
