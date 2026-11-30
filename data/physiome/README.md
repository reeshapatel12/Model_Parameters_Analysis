# Physiome / CellML data

This folder contains CellML/Physiome model metadata, extracted numerical values, supplemental source-file dates and creator metadata, and unit-analysis outputs.

- [`raw/`](raw/README.md): model inventory, parameter records, and PMR source metadata.
- [`processed/`](processed/README.md): parameter records with values normalized to modal units.
- [`statistics/`](statistics/README.md): unit frequencies, modal-unit choices, and model failures.
- [`config/`](config/README.md): default units used by the normalization pipeline.

The extraction is run by [`cellml_models/extract_physiome_params.py`](../../cellml_models/extract_physiome_params.py); each folder README identifies the producer of its files. The supplemental CellML source metadata is created by [`enrich_physiome_metadata.py`](../../cellml_models/enrich_physiome_metadata.py).
