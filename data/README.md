# Data governance

The `data/` tree is for documentation, manifests, and explicitly approved small fixtures. Raw and processed data contents are ignored by Git by default.

## Required metadata for every dataset

Use `manifests/dataset-template.yml` and record:

- dataset name, custodian / publisher, authoritative URL, access date, version / issue date;
- licence, terms of use, attribution, and redistribution restrictions;
- geographic coverage, temporal coverage, spatial / temporal resolution;
- horizontal CRS, vertical datum, units, no-data convention;
- processing steps, transformations, quality limitations, and intended use;
- checksum / stable identifier where appropriate.

The metadata completeness checker is available as
`geospatial.validation.manifest.validate_manifest`. It accepts a mapping
produced by the caller's YAML loader; it does not load or change dataset files.
Missing documented metadata is reported as warnings, while malformed dates,
SHA-256 values, or the template's list fields are reported as errors. Values
such as CRS, resolution, licence, and redistribution terms are not prescribed
by the checker.

## Folder guidance

- `raw/`: original downloaded or received data. Do not modify originals.
- `processed/`: reproducible derived datasets and processing notes.
- `external/`: references to data held outside this repository.
- `manifests/`: tracked metadata and provenance records.

Do not commit credentials, personal data, restricted institutional files, sensitive infrastructure information, or large raster / point-cloud / model outputs. Use approved storage and share only controlled references where permitted.
