# Road exposure under a synthetic flood scenario

Measure a single road against all flood polygons in one scenario. The result
describes geometric overlap only. It cannot establish road closures, safe
routes or future flooding. No real roads, flood observations or campus
datasets are included.

## Run from the repository root

Use Python 3.11 or newer. The example commands are for PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r geospatial/road_exposure/requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s geospatial/road_exposure -v
```

## Example

```python
from shapely.geometry import LineString, box
from geospatial.road_exposure import measure_exposure

# Invented metre offsets from a synthetic origin, no surveyed features.
x, y = 500_000, 3_000_000
road = LineString([(x, y + 3), (x + 8, y + 3)])
flood = box(x + 2, y + 2, x + 6, y + 5)
result = measure_exposure(
    road, [flood], road_crs="EPSG:32643", flood_crs="EPSG:32643"
)
print(result)  # total_m=8, exposed_m=4, percent=50, boundary_m=0, contact='interior'
```

Both endpoints are outside. The interior spans offsets 2 to 6, so exposure
is 4 / 8 × 100 = 50%. Adding another rectangle spanning 4 to 8 with the
same vertical range gives 6 / 8 = 75%. The shared two metres count once.
For alternative scenarios call the function separately.

## Measurement contract

- Both CRS declarations are required. pyproj must resolve them to the same
  two-axis projected CRS with metre units. The example uses WGS 84 / UTM
  zone 43N. Supply preprojected XY coordinates in conventional easting,
  northing order. No reprojection or inference takes place. The caller
  must verify the metadata and projection suitability for the study area.
- Lengths are planar centre-line metres. Pass a simple, nonempty LineString
  or MultiLineString. All parts contribute to one total, so percentages
  are length weighted. Retracing or self-crossing roads are rejected.
- Supply an iterable of valid Polygon or MultiPolygon objects. Holes are
  respected. Pass overlapping shapes as separate valid polygons. Shapely
  dissolves them before measuring. Internal seams disappear. An empty
  collection means no coverage. An empty geometry is invalid.
- Contact is `interior` for positive interior length, otherwise `boundary`
  for a positive length on the dissolved boundary, `point` for isolated
  touches, or `none` for no intersection. Boundary runs are reported in
  `boundary_m` and excluded from `exposed_m`. Percent is 100 times exposed
  length divided by total road length.
- Invalid shapes, nonfinite or extra dimensions, zero-length roads and CRS
  violations raise ValueError. The calculation does not repair inputs.
  Use two-dimensional, full double-precision geometries. No rounding,
  snapping or minimum exposure threshold is applied. Tests compare lengths
  and percentage points to an absolute tolerance of 1e-8. Tiny positive
  overlaps remain positive and near-coincident edges are precision sensitive.
- The fixtures are hand-constructed in test_exposure.py. Raster resolution,
  resampling and vertical datum do not apply to these synthetic vectors.
