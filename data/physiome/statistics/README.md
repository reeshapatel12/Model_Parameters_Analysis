# Physiome unit statistics

- [`failed_models.csv`](failed_models.csv) is written by [`cellml_models/analyze_physiome_units.py`](../../../cellml_models/analyze_physiome_units.py):
  - `model_id`: model identifier.
  - `stage`: pipeline stage where the record failed or was excluded.
  - `details`: reason recorded for the outcome.
- [`unit_frequency.csv`](unit_frequency.csv) is written by `analyze_physiome_units.py`:
  - `record_type`: category of extracted value.
  - `units`: original unit string.
  - `count`: number of records with that unit and category.
- [`modal_units.csv`](modal_units.csv) is written by [`cellml_models/normalize_physiome_params.py`](../../../cellml_models/normalize_physiome_params.py), using [`unit_normalization/common.py`](../../../unit_normalization/common.py):
  - `dimensionality`: physical dimension of the values.
  - `most_common_unit`: selected modal/target unit for that dimension.
  - `count`: number of valid observations with that unit.

[`unit_summary.json`](unit_summary.json) is a JSON summary produced by `analyze_physiome_units.py`.
