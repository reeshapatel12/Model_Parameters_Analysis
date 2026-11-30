# Physiome normalized parameters

[`parameters_normalized.csv`](parameters_normalized.csv) is produced by [`cellml_models/normalize_physiome_params.py`](../../../cellml_models/normalize_physiome_params.py). It contains all columns from [`../raw/parameters_raw.csv`](../raw/README.md), plus:

- `normalized_value`: numeric value converted to the chosen modal unit for its dimension.
- `normalized_units`: chosen target unit.
- `conversion_status`: whether conversion was performed, or why it was not possible.

The original `value` and `units` columns are retained for comparison with the normalized result.
