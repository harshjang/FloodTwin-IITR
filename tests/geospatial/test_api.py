"""Integration tests for the unified geospatial validation API."""

from __future__ import annotations

import builtins
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from geospatial.validation import (
    ValidationStatus,
    validate_dataset,
)


class UnifiedValidationApiTests(unittest.TestCase):
    """Exercise input validation and manifest dispatch without extra packages."""

    def test_manifest_dispatch_returns_shared_report(self) -> None:
        manifest = {
            "dataset_id": "api-test",
            "name": "API test dataset",
            "publisher_or_custodian": "Test custodian",
            "source_url": "https://example.invalid/data",
            "accessed_on": "2025-03-10",
            "published_or_updated_on": "2025-02-01",
            "licence": "Test licence",
            "terms_of_use": "Test terms",
            "attribution": "Test attribution",
            "redistribution_allowed": True,
            "geographic_coverage": "Synthetic area",
            "temporal_coverage": "Not applicable",
            "spatial_resolution": "Not applicable",
            "temporal_resolution": "Not applicable",
            "horizontal_crs": "EPSG:4326",
            "units": "m",
            "no_data_convention": "Not applicable",
            "processing_history": ["Synthetic input"],
            "known_limitations": ["Synthetic input"],
            "intended_use": "API test",
        }

        report = validate_dataset(manifest, input_type="manifest")

        self.assertEqual(report.status, ValidationStatus.PASSED)
        self.assertEqual(report.dataset.dataset_id, "api-test")
        self.assertEqual(json.loads(report.to_json())["summary"]["status"], "passed")

    def test_manifest_dispatch_combines_incomplete_warnings_and_invalid_errors(self) -> None:
        report = validate_dataset(
            {
                "dataset_id": "partial-record",
                "name": "Partial record",
                "accessed_on": "not-a-date",
                "checksum_sha256": "not-a-checksum",
            },
            input_type="manifest",
        )

        rule_ids = {issue.rule_id for issue in report.issues}
        self.assertEqual(report.status, ValidationStatus.ERROR)
        self.assertIn("manifest.field.incomplete", rule_ids)
        self.assertIn("manifest.field.invalid", rule_ids)
        self.assertTrue(report.validation_completed)

    def test_raster_dispatch_integration(self) -> None:
        if importlib.util.find_spec("rasterio") is None:
            self.skipTest("Rasterio is optional")
        import numpy as np
        import rasterio
        from affine import Affine

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "api.tif"
            with rasterio.open(
                path,
                "w",
                driver="GTiff",
                width=2,
                height=2,
                count=1,
                dtype="uint8",
                crs="EPSG:4326",
                transform=Affine(1, 0, 0, 0, -1, 2),
            ) as target:
                target.write(np.ones((2, 2), dtype="uint8"), 1)

            report = validate_dataset(path, input_type="raster")

        self.assertEqual(report.status, ValidationStatus.PASSED)
        self.assertEqual(report.dataset.data_type, "raster")

    def test_raster_dispatch_preserves_validator_findings(self) -> None:
        if importlib.util.find_spec("rasterio") is None:
            self.skipTest("Rasterio is optional")
        import numpy as np
        import rasterio
        from affine import Affine

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "no_crs.tif"
            with rasterio.open(
                path,
                "w",
                driver="GTiff",
                width=2,
                height=2,
                count=1,
                dtype="uint8",
                transform=Affine(1, 0, 0, 0, -1, 2),
            ) as target:
                target.write(np.ones((2, 2), dtype="uint8"), 1)

            report = validate_dataset(path, input_type="raster")

        self.assertEqual(report.status, ValidationStatus.WARNING)
        self.assertIn("raster.crs.missing", [issue.rule_id for issue in report.issues])

    def test_vector_dispatch_integration(self) -> None:
        if (
            importlib.util.find_spec("fiona") is None
            or importlib.util.find_spec("shapely") is None
        ):
            self.skipTest("Fiona and Shapely are optional")
        import fiona
        from shapely.geometry import Point, mapping

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "api.gpkg"
            with fiona.open(
                path,
                "w",
                driver="GPKG",
                layer="points",
                schema={"geometry": "Point", "properties": {"name": "str"}},
                crs="EPSG:4326",
            ) as target:
                target.write(
                    {"geometry": mapping(Point(1, 2)), "properties": {"name": "A"}}
                )

            report = validate_dataset(path, input_type="vector", layer="points")

        self.assertEqual(report.status, ValidationStatus.PASSED)
        self.assertEqual(report.dataset.metadata["vector"]["layer_name"], "points")

    def test_vector_dispatch_preserves_structured_open_error(self) -> None:
        if (
            importlib.util.find_spec("fiona") is None
            or importlib.util.find_spec("shapely") is None
        ):
            self.skipTest("Fiona and Shapely are optional")

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "not_a_vector.gpkg"
            path.write_text("not a GeoPackage", encoding="utf-8")

            report = validate_dataset(path, input_type="vector")

        self.assertEqual(report.status, ValidationStatus.ERROR)
        self.assertEqual(report.issues[0].rule_id, "vector.open.failed")
        self.assertTrue(report.validation_completed)

    def test_unsupported_input_type_is_structured_error(self) -> None:
        report = validate_dataset("data.tif", input_type="unknown")

        self.assertEqual(report.status, ValidationStatus.ERROR)
        self.assertEqual(report.issues[0].rule_id, "validation.input_type.unsupported")
        self.assertTrue(report.validation_completed)

    def test_non_string_input_type_is_structured_error(self) -> None:
        report = validate_dataset("data.tif", input_type=1)  # type: ignore[arg-type]

        self.assertEqual(report.status, ValidationStatus.ERROR)
        self.assertEqual(report.issues[0].rule_id, "validation.input_type.unsupported")

    def test_missing_optional_fiona_is_structured_through_unified_api(self) -> None:
        real_import = builtins.__import__

        def without_fiona(name: str, *args: object, **kwargs: object) -> object:
            if name == "fiona":
                raise ModuleNotFoundError("No module named 'fiona'", name="fiona")
            return real_import(name, *args, **kwargs)

        with patch("builtins.__import__", side_effect=without_fiona):
            report = validate_dataset("missing.gpkg", input_type="vector")

        self.assertEqual(report.status, ValidationStatus.ERROR)
        self.assertEqual(report.issues[0].rule_id, "vector.dependencies.missing")
        self.assertTrue(report.validation_completed)

    def test_invalid_source_and_layer_arguments_are_structured_errors(self) -> None:
        invalid_raster = validate_dataset({}, input_type="raster")
        raster_with_layer = validate_dataset("data.tif", input_type="raster", layer=0)
        manifest_with_layer = validate_dataset({}, input_type="manifest", layer="x")
        vector_with_boolean_layer = validate_dataset("data.gpkg", input_type="vector", layer=True)

        for report in (
            invalid_raster,
            raster_with_layer,
            manifest_with_layer,
            vector_with_boolean_layer,
        ):
            self.assertEqual(report.status, ValidationStatus.ERROR)
            self.assertEqual(report.issues[0].rule_id, "validation.arguments.invalid")

    def test_root_import_does_not_load_optional_geospatial_libraries(self) -> None:
        repository_root = Path(__file__).resolve().parents[2]
        code = (
            "import sys; import geospatial.validation as v; "
            "assert callable(v.validate_dataset); "
            "assert 'rasterio' not in sys.modules; "
            "assert 'fiona' not in sys.modules; "
            "assert 'shapely' not in sys.modules"
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=repository_root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
