"""Unit tests for read-only raster metadata validation."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine

from geospatial.validation import ValidationSeverity, ValidationStatus
from geospatial.validation.raster import validate_raster


class RasterValidationTests(unittest.TestCase):
    """Exercise Rasterio validation with tiny temporary GeoTIFFs."""

    def _write_raster(
        self,
        path: Path,
        *,
        crs: str | None = "EPSG:32644",
        transform: Affine = Affine(10, 0, 100, 0, -10, 240),
        nodata: float | None = -9999.0,
        count: int = 1,
    ) -> None:
        """Create a small synthetic GeoTIFF for a test."""
        with rasterio.open(
            path,
            mode="w",
            driver="GTiff",
            width=4,
            height=4,
            count=count,
            dtype="float32",
            crs=crs,
            transform=transform,
            nodata=nodata,
        ) as dataset:
            pixels = np.arange(16, dtype=np.float32).reshape((4, 4))
            for band in range(1, count + 1):
                dataset.write(pixels, band)

    @staticmethod
    def _sha256(path: Path) -> str:
        """Return a file checksum for the source-integrity assertion."""
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for block in iter(lambda: source.read(65536), b""):
                digest.update(block)
        return digest.hexdigest()

    def test_valid_rotated_sheared_raster_and_nan_nodata(self) -> None:
        """Accept an invertible sheared grid and serialize NaN NoData safely."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sheared.tif"
            transform = Affine(2, 0.5, 100, 0.25, -3, 200)
            self._write_raster(path, transform=transform, nodata=float("nan"))
            before = self._sha256(path)

            report = validate_raster(path)

            self.assertEqual(report.status, ValidationStatus.PASSED)
            self.assertTrue(report.validation_completed)
            payload = json.loads(report.to_json())
            raster = payload["dataset"]["metadata"]["raster"]
            self.assertEqual(raster["dimensions"], {"width": 4, "height": 4, "band_count": 1})
            self.assertEqual(raster["transform"]["b"], 0.5)
            self.assertEqual(raster["transform"]["d"], 0.25)
            self.assertAlmostEqual(raster["resolution"][0], (2**2 + 0.25**2) ** 0.5)
            self.assertEqual(payload["dataset"]["bounds"], [100.0, 188.0, 110.0, 201.0])
            self.assertEqual(raster["bands"][0]["nodata"], "NaN")
            self.assertTrue(raster["bands"][0]["mask_flags"])
            self.assertEqual(self._sha256(path), before)

    def test_missing_crs_and_nodata_are_warning_and_info(self) -> None:
        """Report missing CRS as warning and missing NoData as information."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing_metadata.tif"
            self._write_raster(path, crs=None, nodata=None)
            before = self._sha256(path)

            report = validate_raster(path)

            self.assertEqual(report.status, ValidationStatus.WARNING)
            self.assertIn("raster.crs.missing", [issue.rule_id for issue in report.issues])
            nodata_issues = [issue for issue in report.issues if issue.rule_id == "raster.nodata.missing"]
            self.assertEqual(len(nodata_issues), 1)
            self.assertIs(nodata_issues[0].severity, ValidationSeverity.INFO)
            self.assertIsNone(report.dataset.crs)
            self.assertEqual(self._sha256(path), before)

    def test_singular_transform_is_error(self) -> None:
        """Reject an affine grid whose column and row vectors are dependent."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "singular.tif"
            self._write_raster(path, transform=Affine(1, 2, 100, 2, 4, 200))
            before = self._sha256(path)

            report = validate_raster(path)

            self.assertEqual(report.status, ValidationStatus.ERROR)
            self.assertIn("raster.transform.singular", [issue.rule_id for issue in report.issues])
            self.assertEqual(self._sha256(path), before)

    def test_unreadable_file_returns_structured_error_without_modification(self) -> None:
        """Return an error report for unsupported input instead of raising."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "not_a_raster.tif"
            path.write_text("not a GeoTIFF", encoding="utf-8")
            before = self._sha256(path)

            report = validate_raster(path)

            self.assertEqual(report.status, ValidationStatus.ERROR)
            self.assertEqual(len(report.issues), 1)
            self.assertEqual(report.issues[0].rule_id, "raster.open.failed")
            self.assertTrue(report.validation_completed)
            self.assertEqual(self._sha256(path), before)


if __name__ == "__main__":
    unittest.main()
