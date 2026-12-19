"""Tests for documented dataset manifest validation rules."""

from __future__ import annotations

import json
import unittest
from datetime import date

from geospatial.validation import ValidationSeverity, ValidationStatus
from geospatial.validation.manifest import validate_manifest


def complete_manifest() -> dict[str, object]:
    """Return a small synthetic manifest satisfying documented fields."""
    return {
        "dataset_id": "synthetic-dem-01",
        "name": "Synthetic elevation dataset",
        "publisher_or_custodian": "Example Mapping Agency",
        "source_url": "https://example.invalid/dem",
        "accessed_on": "2025-03-10",
        "published_or_updated_on": "2025-02-01",
        "version": "2025.1",
        "licence": "CC BY 4.0",
        "terms_of_use": "Redistribution and attribution under CC BY 4.0",
        "attribution": "Example Mapping Agency",
        "redistribution_allowed": True,
        "geographic_coverage": "Synthetic test area",
        "temporal_coverage": "Not applicable",
        "spatial_resolution": "30 m",
        "temporal_resolution": "Not applicable",
        "horizontal_crs": "EPSG:4326",
        "vertical_datum": None,
        "units": "m",
        "no_data_convention": "-9999",
        "processing_history": ["Synthetic fixture; no processing performed"],
        "known_limitations": ["Synthetic data only"],
        "intended_use": "Validation tests",
        "checksum_sha256": "a" * 64,
    }


class ManifestValidationTests(unittest.TestCase):
    """Check explicit manifest completeness and structural rules."""

    def test_complete_manifest_passes_and_serializes(self) -> None:
        report = validate_manifest(complete_manifest())

        self.assertEqual(report.status, ValidationStatus.PASSED)
        self.assertTrue(report.validation_completed)
        self.assertEqual(report.dataset.dataset_id, "synthetic-dem-01")
        payload = json.loads(report.to_json())
        self.assertEqual(
            payload["dataset"]["metadata"]["manifest"]["required_field_count"], 18
        )

    def test_missing_required_fields_are_warnings(self) -> None:
        manifest = complete_manifest()
        del manifest["source_url"]
        manifest["licence"] = None
        del manifest["terms_of_use"]
        manifest["attribution"] = "  "

        report = validate_manifest(manifest)

        self.assertEqual(report.status, ValidationStatus.WARNING)
        incomplete = {
            issue.location
            for issue in report.issues
            if issue.rule_id == "manifest.field.incomplete"
        }
        self.assertTrue(
            {
                "field:source_url",
                "field:licence",
                "field:terms_of_use",
                "field:attribution",
            }.issubset(incomplete)
        )

    def test_template_placeholders_and_unknown_redistribution_are_warnings(self) -> None:
        manifest = complete_manifest()
        manifest["dataset_id"] = "example-dataset"
        manifest["name"] = "Replace with official dataset title"
        manifest["redistribution_allowed"] = "unknown"

        report = validate_manifest(manifest)

        incomplete_fields = {
            issue.location
            for issue in report.issues
            if issue.rule_id == "manifest.field.incomplete"
        }
        self.assertIn("field:name", incomplete_fields)
        self.assertIn("field:dataset_id", incomplete_fields)
        self.assertIn("field:redistribution_allowed", incomplete_fields)

    def test_version_or_publication_date_is_sufficient(self) -> None:
        manifest = complete_manifest()
        manifest["version"] = None
        manifest["published_or_updated_on"] = date(2025, 2, 1)

        report = validate_manifest(manifest)

        self.assertNotIn(
            "field:version|published_or_updated_on",
            [issue.location for issue in report.issues],
        )

    def test_invalid_dates_are_errors(self) -> None:
        manifest = complete_manifest()
        manifest["accessed_on"] = "2025-02-30"
        manifest["published_or_updated_on"] = "02/01/2025"

        report = validate_manifest(manifest)

        invalid_dates = {
            issue.location
            for issue in report.issues
            if issue.rule_id == "manifest.field.invalid"
        }
        self.assertEqual(
            invalid_dates,
            {"field:accessed_on", "field:published_or_updated_on"},
        )
        self.assertEqual(report.status, ValidationStatus.ERROR)

    def test_malformed_lists_and_checksum_are_errors(self) -> None:
        manifest = complete_manifest()
        manifest["processing_history"] = "not a list"
        manifest["known_limitations"] = {"item": "not a list"}
        manifest["checksum_sha256"] = "not-a-digest"

        report = validate_manifest(manifest)

        invalid_fields = {
            issue.location
            for issue in report.issues
            if issue.rule_id == "manifest.field.invalid"
        }
        self.assertEqual(
            invalid_fields,
            {
                "field:processing_history",
                "field:known_limitations",
                "field:checksum_sha256",
            },
        )

    def test_optional_metadata_is_not_assumed(self) -> None:
        manifest = complete_manifest()
        manifest["vertical_datum"] = None
        manifest["checksum_sha256"] = None
        manifest["dataset_id"] = None

        report = validate_manifest(manifest)

        self.assertEqual(report.status, ValidationStatus.PASSED)

    def test_optional_checksum_placeholder_is_a_warning(self) -> None:
        manifest = complete_manifest()
        manifest["checksum_sha256"] = "example-checksum"

        report = validate_manifest(manifest)

        self.assertEqual(report.status, ValidationStatus.WARNING)
        self.assertIn(
            "field:checksum_sha256",
            [issue.location for issue in report.issues],
        )

    def test_non_mapping_input_returns_structured_error(self) -> None:
        report = validate_manifest([])  # type: ignore[arg-type]

        self.assertEqual(report.status, ValidationStatus.ERROR)
        self.assertEqual(report.issues[0].rule_id, "manifest.structure.invalid")
        self.assertTrue(report.validation_completed)

    def test_unknown_fields_are_forward_compatible(self) -> None:
        manifest = complete_manifest()
        manifest["future_project_extension"] = "retained by caller"

        report = validate_manifest(manifest)

        self.assertEqual(report.status, ValidationStatus.PASSED)
        self.assertIn(
            "future_project_extension",
            report.dataset.metadata["manifest"]["fields_present"],
        )


if __name__ == "__main__":
    unittest.main()
