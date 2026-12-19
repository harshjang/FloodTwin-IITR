# Geospatial workflows

Reserved for terrain, drainage, raster / vector processing, coordinate transformations, spatial overlays, and GIS utilities.

Processing workflows should document their coordinate reference system,
vertical datum where relevant, units, pixel size / scale, no-data handling,
resampling method, and source lineage. The validation component records CRS
metadata and warns when it is missing; a reported CRS does not establish CRS
compatibility, suitability, or equivalence. Cross-dataset CRS comparison is
outside its current scope.

## Dataset validation

The validation package provides read-only raster and vector inspection with
structured reports. Install the core Rasterio dependency with
`python -m pip install -r requirements.txt`. Vector support is optional; install
Fiona and Shapely with `python -m pip install -r requirements-vector.txt`.
Shared models, the unified API, and manifest checks do not require those vector
dependencies. Raster validation reads metadata only, without scanning pixels.
Vector validation is available from
`geospatial.validation.vector.validate_vector`; it streams features and reports
layer metadata, attribute schema, and aggregate null, empty, invalid, or
unreadable geometry findings. It does not repair geometries, change CRS, or
write to source datasets.

Fiona and Shapely are imported only when vector validation is called.

Manifest metadata can be checked with
`geospatial.validation.manifest.validate_manifest(mapping)`. Pass it a mapping
loaded from `data/manifests/dataset-template.yml`; YAML parsing is left to the
caller, so this check adds no parser dependency. Missing required provenance
fields (including licence terms) and untouched template values are warnings.
Invalid dates, SHA-256 syntax, and documented list fields are errors. It does
not enforce a target CRS, resolution, licence choice, or other project-specific
dataset value. It does not calculate a checksum or compare manifest claims with
the dataset; use the raster or vector report for file metadata. Manifest input
must already be a mapping loaded by the calling application.

### Unified entry point

Use the package-level `validate_dataset` function when the input type is known:

```python
from geospatial.validation import validate_dataset

raster_report = validate_dataset("data/raw/dem.tif", input_type="raster")
vector_report = validate_dataset(
    "data/raw/rivers.gpkg", input_type="vector", layer="rivers"
)

# This abbreviated mapping demonstrates dispatch; missing fields warn.
manifest_report = validate_dataset(
    {"dataset_id": "dem-2025", "name": "Elevation"},
    input_type="manifest",
)
```

The manifest mapping above is abbreviated, so required-field warnings are
expected. A full manifest should be loaded by the application with its chosen
YAML parser before passing it to the validator; no YAML library is required by
this package.

All three calls return the shared `ValidationReport`. The `layer` argument is
only accepted for vector inputs. The dispatcher imports Rasterio, Fiona, and
Shapely only when the corresponding validator is selected.

### Installation and tests

All profiles below were tested with Python 3.13.5. The full-suite baseline is
Rasterio 1.4.4, Fiona 1.10.1, and Shapely 2.1.2. These are verified versions,
not a claim that every version permitted by the dependency ranges is supported.
No other Python version or package-version tuple is currently claimed as
verified.

On Windows, create a clean environment with Python 3.13 available as `py -3.13`:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-vector.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

On Linux or macOS, use the Python 3.13 interpreter explicitly:

```sh
python3.13 -m venv .venv
.venv/bin/python --version
.venv/bin/python -m pip install -r requirements.txt -r requirements-vector.txt
.venv/bin/python -m unittest discover -s tests -t . -v
```

The exact command that runs the full suite is
`python -m unittest discover -s tests -t . -v`, invoked with the environment's
Python executable. The suite currently contains 43 tests.

The following optional-dependency profiles were also run in clean Python
3.13.5 environments:

| Profile | Installed geospatial libraries | Test command scope and result |
| --- | --- | --- |
| Minimal | None | Package/API and manifest tests: 21 run, 4 expected skips; import and structured missing-Fiona smoke check passed. |
| Raster-only | Rasterio 1.4.4 | Raster, API, and manifest tests: 25 run, 2 expected vector skips. |
| Fiona-only | Fiona 1.10.1; no Shapely | Optional dependency tests: 2 passed, including structured missing-Shapely behavior. |
| Vector-only | Fiona 1.10.1, Shapely 2.1.2; no Rasterio | Vector, API, and manifest tests: 39 run, 2 expected raster skips. |
| Full | Rasterio 1.4.4, Fiona 1.10.1, Shapely 2.1.2 | Complete suite: 43 passed. |

Rasterio is installed from `requirements.txt`; Fiona and Shapely are installed
separately from `requirements-vector.txt`. Package-level imports and manifest
validation work without geospatial packages. The CI workflow checks a minimal
environment, Rasterio-only, Fiona-only, vector-only, and full dependency
profiles. Tests in a profile that lacks an unrelated optional dependency are
intentionally skipped where appropriate.

The synthetic tests verify metadata and geometry behavior only. Raster
validation does not inspect pixel values, and neither validator establishes
cross-dataset CRS compatibility or suitability. Manifest validation checks
documented metadata structure but does not verify source datasets or calculate
checksums.
