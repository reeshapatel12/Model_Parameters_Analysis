# VCell normalized parameters

[`parameters_normalized.csv`](parameters_normalized.csv) is produced by [`vcell_models/normalize_vcell_params.py`](../../../vcell_models/normalize_vcell_params.py). It retains every column from [`../raw/parameters_raw.csv`](../raw/README.md) and adds:

- `normalized_value`: numeric value converted to the chosen modal unit for its physical dimension.
- `normalized_units`: selected target unit.
- `conversion_status`: conversion outcome or reason no conversion was possible.

The original `value` and `units` columns remain available beside the normalized result.
