"""Unit tests for read-only vector dataset validation."""

from __future__ import annotations

import builtins
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import PropertyMock, patch

try:
    import fiona
    from shapely.geometry import LineString, Point, Polygon, mapping
except ImportError:
    fiona = None
    LineString = Point = Polygon = mapping = None

from geospatial.validation import ValidationSeverity, ValidationStatus
from geospatial.validation.vector import validate_vector


@unittest.skipUnless(
    fiona is not None and mapping is not None,
    "Fiona and Shapely are optional vector-test dependencies",
)
class VectorValidationTests(unittest.TestCase):
    """Exercise vector validation with temporary synthetic GeoPackages."""

    @staticmethod
    def _sha256(path: Path) -> str:
        """Return a checksum for asserting that validation did not write input."""
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for block in iter(lambda: source.read(65536), b""):
                digest.update(block)
        return digest.hexdigest()

    @staticmethod
    def _write_layer(
        path: Path,
        *,
        layer: str,
        geometry_type: str,
        features: list[dict[str, object | None]] | None = None,
        crs: str | None = "EPSG:4326",
    ) -> None:
        """Write one small synthetic GeoPackage layer for use by a test."""
        schema = {
            "geometry": geometry_type,
            "properties": {"label": "str", "rank": "int"},
        }
        with fiona.open(
            path,
            mode="w",
            driver="GPKG",
            layer=layer,
            schema=schema,
            crs=crs,
        ) as destination:
            for index, feature in enumerate(features or []):
                destination.write(
                    {
                        "geometry": feature.get("geometry"),
                        "properties": {
                            "label": f"feature-{index}",
                            "rank": index,
                        },
                    }
                )

    @staticmethod
    def _feature(geometry: object | None) -> dict[str, object | None]:
        return {"geometry": mapping(geometry) if geometry is not None else None}

    @staticmethod
    def _bounds_error(message: str) -> Any:
        """Patch Fiona bounds access to raise a controlled driver error."""
        from fiona.errors import DriverError

        return patch(
            "fiona.collection.Collection.bounds",
            new_callable=PropertyMock,
            side_effect=DriverError(message),
        )

    def test_valid_point_line_and_polygon_layers_report_schema_and_crs(self) -> None:
        """Report per-layer type, CRS, feature count, and attribute schema."""
        geometries = (
            ("Point", Point(1, 2)),
            ("LineString", LineString([(0, 0), (1, 1)])),
            ("Polygon", Polygon([(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)])),
        )
        for geometry_type, geometry in geometries:
            with self.subTest(geometry_type=geometry_type), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "valid.gpkg"
                self._write_layer(
                    path,
                    layer="features",
                    geometry_type=geometry_type,
                    features=[self._feature(geometry)],
                )
                with fiona.open(path, mode="r", layer="features") as source:
                    expected_attribute_schema = [
                        {"name": str(field_name), "type": str(field_type)}
                        for field_name, field_type in source.schema[
                            "properties"
                        ].items()
                    ]
                before = self._sha256(path)

                report = validate_vector(path)

                self.assertEqual(report.status, ValidationStatus.PASSED)
                self.assertEqual(report.dataset.format, "GPKG")
                self.assertIsNotNone(report.dataset.crs)
                self.assertIsNotNone(report.dataset.bounds)
                self.assertEqual(len(report.dataset.bounds), 4)
                vector = report.to_dict()["dataset"]["metadata"]["vector"]
                self.assertEqual(vector["layer_name"], "features")
                self.assertEqual(vector["feature_count"], 1)
                self.assertEqual(vector["declared_geometry_type"], geometry_type)
                self.assertEqual(vector["observed_geometry_types"], {geometry_type: 1})
                self.assertEqual(
                    vector["attribute_schema"],
                    expected_attribute_schema,
                )
                json.loads(report.to_json())
                self.assertEqual(self._sha256(path), before)

    def test_missing_crs_is_warning(self) -> None:
        """Report absent CRS without inventing a replacement."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "no_crs.gpkg"
            self._write_layer(
                path,
                layer="features",
                geometry_type="Point",
                features=[self._feature(Point(1, 2))],
                crs=None,
            )

            report = validate_vector(path)

            self.assertIsNone(report.dataset.crs)
            issue = next(issue for issue in report.issues if issue.rule_id == "vector.crs.missing")
            self.assertIs(issue.severity, ValidationSeverity.WARNING)

    def test_empty_layer_is_informational(self) -> None:
        """Report a readable layer with no features as informational."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.gpkg"
            self._write_layer(path, layer="empty", geometry_type="Point")

            report = validate_vector(path)

            self.assertEqual(report.status, ValidationStatus.PASSED)
            self.assertIn("vector.layer.empty", [issue.rule_id for issue in report.issues])
            self.assertEqual(report.dataset.metadata["vector"]["feature_count"], 0)
            self.assertIsNone(report.dataset.bounds)

    def test_expected_no_extent_error_on_empty_layer_returns_none_bounds(self) -> None:
        """Treat Fiona's known empty-layer extent error as unavailable bounds."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty_bounds_error.gpkg"
            self._write_layer(path, layer="empty", geometry_type="Point")

            with self._bounds_error("Driver was not able to calculate bounds"):
                report = validate_vector(path)

            self.assertEqual(report.status, ValidationStatus.PASSED)
            self.assertIsNone(report.dataset.bounds)
            self.assertIn("vector.layer.empty", [issue.rule_id for issue in report.issues])

    def test_expected_no_extent_error_on_all_null_layer_returns_none_bounds(self) -> None:
        """Treat Fiona's known all-null extent error as unavailable bounds."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "null_bounds_error.gpkg"
            self._write_layer(
                path,
                layer="features",
                geometry_type="Point",
                features=[self._feature(None), self._feature(None)],
            )

            with self._bounds_error("Driver was not able to calculate bounds"):
                report = validate_vector(path)

            self.assertEqual(report.status, ValidationStatus.WARNING)
            self.assertIsNone(report.dataset.bounds)
            self.assertEqual(report.dataset.metadata["vector"]["geometry_counts"]["null"], 2)

    def test_unexpected_driver_error_on_empty_layer_is_structured_error(self) -> None:
        """Do not hide an unrelated bounds DriverError on an empty layer."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty_bounds_failure.gpkg"
            self._write_layer(path, layer="empty", geometry_type="Point")

            with self._bounds_error("synthetic unrelated bounds failure"):
                report = validate_vector(path)

            self.assertEqual(report.status, ValidationStatus.ERROR)
            self.assertEqual(report.issues[0].rule_id, "vector.open.failed")
            self.assertEqual(report.issues[0].details["exception_type"], "DriverError")

    def test_no_extent_driver_error_on_non_null_geometry_is_structured_error(self) -> None:
        """Do not hide the known no-extent error when features have geometry."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "geometry_bounds_failure.gpkg"
            self._write_layer(
                path,
                layer="features",
                geometry_type="Point",
                features=[self._feature(Point(1, 2))],
            )

            with self._bounds_error("Driver was not able to calculate bounds"):
                report = validate_vector(path)

            self.assertEqual(report.status, ValidationStatus.ERROR)
            self.assertEqual(report.issues[0].rule_id, "vector.open.failed")
            self.assertEqual(report.issues[0].details["exception_type"], "DriverError")

    def test_missing_geometry_schema_is_warning(self) -> None:
        """Warn when a readable layer has no declared geometry field."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "attribute_table.gpkg"
            self._write_layer(
                path,
                layer="attributes",
                geometry_type="None",
                features=[self._feature(None)],
            )

            report = validate_vector(path)

            issue = next(
                issue
                for issue in report.issues
                if issue.rule_id == "vector.geometry.schema.missing"
            )
            self.assertIs(issue.severity, ValidationSeverity.WARNING)
            self.assertIsNone(report.dataset.bounds)

    def test_null_empty_and_invalid_geometries_are_aggregated(self) -> None:
        """Distinguish null, empty, and invalid geometry findings."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "geometry_issues.gpkg"
            bowtie = Polygon([(0, 0), (2, 2), (2, 0), (0, 2), (0, 0)])
            self._write_layer(
                path,
                layer="features",
                geometry_type="Unknown",
                features=[
                    self._feature(None),
                    self._feature(Point(9, 9)),
                    self._feature(bowtie),
                ],
            )
            from shapely.geometry import shape

            calls = 0

            def return_empty_for_first_geometry(value: object) -> object:
                nonlocal calls
                calls += 1
                if calls == 1:
                    return Point()
                return shape(value)

            with patch(
                "shapely.geometry.shape", side_effect=return_empty_for_first_geometry
            ):
                report = validate_vector(path)

            rules = {issue.rule_id: issue for issue in report.issues}
            self.assertIn("vector.geometry.null", rules)
            self.assertIn("vector.geometry.empty", rules)
            self.assertIn("vector.geometry.invalid", rules)
            self.assertIs(rules["vector.geometry.null"].severity, ValidationSeverity.WARNING)
            self.assertIs(rules["vector.geometry.empty"].severity, ValidationSeverity.WARNING)
            self.assertIs(rules["vector.geometry.invalid"].severity, ValidationSeverity.ERROR)
            counts = report.dataset.metadata["vector"]["geometry_counts"]
            self.assertEqual(counts["null"], 1)
            self.assertEqual(counts["empty"], 1)
            self.assertEqual(counts["invalid"], 1)

    def test_invalid_geometry_sample_is_bounded(self) -> None:
        """Retain at most ten feature examples while counting all invalids."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "many_invalid.gpkg"
            bowtie = Polygon([(0, 0), (2, 2), (2, 0), (0, 2), (0, 0)])
            self._write_layer(
                path,
                layer="features",
                geometry_type="Polygon",
                features=[self._feature(bowtie) for _ in range(13)],
            )

            report = validate_vector(path)

            issue = next(issue for issue in report.issues if issue.rule_id == "vector.geometry.invalid")
            self.assertEqual(issue.details["count"], 13)
            self.assertEqual(len(issue.details["samples"]), 10)
            self.assertEqual(issue.details["sample_limit"], 10)
            self.assertTrue(issue.details["samples_truncated"])

    def test_unreadable_geometry_is_counted_and_scan_continues(self) -> None:
        """Convert per-feature geometry decoding failures into aggregate errors."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unreadable_geometry.gpkg"
            self._write_layer(
                path,
                layer="features",
                geometry_type="Point",
                features=[self._feature(Point(1, 2)), self._feature(Point(3, 4))],
            )
            from shapely.geometry import shape

            calls = 0

            def fail_first_geometry(value: object) -> object:
                nonlocal calls
                calls += 1
                if calls == 1:
                    raise ValueError("synthetic malformed geometry")
                return shape(value)

            with patch("shapely.geometry.shape", side_effect=fail_first_geometry):
                report = validate_vector(path)

            issue = next(issue for issue in report.issues if issue.rule_id == "vector.geometry.unreadable")
            self.assertEqual(issue.details["count"], 1)
            self.assertTrue(report.dataset.metadata["vector"]["feature_scan_complete"])
            self.assertEqual(report.dataset.metadata["vector"]["geometry_counts"]["valid"], 1)

    def test_mixed_geometry_types_are_reported_not_rejected(self) -> None:
        """Inventory mixed types without imposing a required geometry type."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mixed.gpkg"
            self._write_layer(
                path,
                layer="features",
                geometry_type="Unknown",
                features=[
                    self._feature(Point(1, 2)),
                    self._feature(LineString([(0, 0), (1, 1)])),
                ],
            )

            report = validate_vector(path)

            self.assertEqual(report.status, ValidationStatus.PASSED)
            self.assertEqual(
                report.dataset.metadata["vector"]["observed_geometry_types"],
                {"LineString": 1, "Point": 1},
            )

    def test_multiple_layers_require_explicit_selection(self) -> None:
        """Reject ambiguous defaults and validate an explicitly named layer."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "multiple.gpkg"
            self._write_layer(
                path,
                layer="points",
                geometry_type="Point",
                features=[self._feature(Point(1, 2))],
            )
            self._write_layer(
                path,
                layer="lines",
                geometry_type="LineString",
                features=[self._feature(LineString([(0, 0), (1, 1)]))],
            )

            ambiguous_report = validate_vector(path)
            selected_report = validate_vector(path, layer="lines")

            self.assertEqual(ambiguous_report.status, ValidationStatus.ERROR)
            self.assertEqual(ambiguous_report.issues[0].rule_id, "vector.open.failed")
            self.assertEqual(selected_report.dataset.metadata["vector"]["layer_name"], "lines")

    def test_boolean_layer_index_is_rejected(self) -> None:
        """Reject bool, despite bool being a subclass of int in Python."""
        report = validate_vector("unused.gpkg", layer=True)

        self.assertEqual(report.status, ValidationStatus.ERROR)
        self.assertEqual(report.issues[0].rule_id, "vector.open.failed")
        self.assertEqual(report.issues[0].details["requested_layer_type"], "bool")

    def test_unreadable_input_returns_structured_error(self) -> None:
        """Return an error report rather than raising for a non-vector file."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "not_vector.gpkg"
            path.write_text("not a GeoPackage", encoding="utf-8")

            report = validate_vector(path)

            self.assertEqual(report.status, ValidationStatus.ERROR)
            self.assertEqual(report.issues[0].rule_id, "vector.open.failed")
            self.assertTrue(report.validation_completed)

    def test_source_checksum_is_unchanged(self) -> None:
        """Verify successful validation does not modify the GeoPackage bytes."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unchanged.gpkg"
            self._write_layer(
                path,
                layer="features",
                geometry_type="Point",
                features=[self._feature(Point(1, 2))],
            )
            before = self._sha256(path)

            validate_vector(path)

            self.assertEqual(self._sha256(path), before)
class OptionalDependencyTests(unittest.TestCase):
    """Check dependency errors without requiring the optional packages."""

    def test_missing_fiona_dependency_returns_structured_error(self) -> None:
        """Report missing Fiona through the shared result models."""
        real_import = builtins.__import__

        def without_fiona(name: str, *args: object, **kwargs: object) -> object:
            if name == "fiona":
                raise ModuleNotFoundError("No module named 'fiona'", name="fiona")
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=without_fiona):
            report = validate_vector("missing.gpkg")

        self.assertEqual(report.status, ValidationStatus.ERROR)
        self.assertEqual(report.issues[0].rule_id, "vector.dependencies.missing")
        self.assertEqual(report.issues[0].details["missing_dependency"], "fiona")

    @unittest.skipUnless(importlib.util.find_spec("fiona"), "Fiona is needed to isolate missing Shapely")
    def test_missing_shapely_dependency_returns_structured_error(self) -> None:
        """Report missing Shapely while Fiona is available."""
        real_import = builtins.__import__

        def without_shapely(name: str, *args: object, **kwargs: object) -> object:
            if name == "shapely.geometry":
                raise ModuleNotFoundError("No module named 'shapely'", name="shapely")
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=without_shapely):
            report = validate_vector("missing.gpkg")

        self.assertEqual(report.status, ValidationStatus.ERROR)
        self.assertEqual(report.issues[0].rule_id, "vector.dependencies.missing")
        self.assertEqual(report.issues[0].details["missing_dependency"], "shapely")


if __name__ == "__main__":
    unittest.main()
