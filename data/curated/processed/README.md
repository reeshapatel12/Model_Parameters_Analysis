# Curated BioModels processed parameters

[`parameters_normalized.csv`](parameters_normalized.csv) is produced by [`curated_biomodels/normalize_params.py`](../../../curated_biomodels/normalize_params.py). It contains the same model context and parameter columns as [`../raw/parameters_raw.csv`](../raw/parameters_raw.csv), followed by:

- `normalized_value`: reserved for a value converted to a selected unit; the current script leaves it blank.
- `normalized_units`: reserved for the target unit; the current script leaves it blank.
- `conversion_status`: status of normalization; the current script writes `not_attempted`.

The filename is retained for pipeline compatibility; this version of the script does not perform unit conversion.
