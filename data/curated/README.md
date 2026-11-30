# Curated BioModels data

This folder contains model and element data for curated BioModels. Its subfolders separate the extracted source tables, normalized parameters, unit reports, default-unit configuration, and model/species annotations:

- [`raw/`](raw/README.md): extracted parameter rows and model metadata.
- [`processed/`](processed/README.md): parameter table with normalization columns.
- [`statistics/`](statistics/README.md): unit frequencies and records that could not be normalized.
- [`config/`](config/README.md): selected default units used by the unit workflow.
- [`annotations/`](annotations/README.md): model- and species-level ontology annotation tables.

The pipeline scripts live under `curated_biomodels/`; each subfolder README names the producer for its files. The main raw extraction is [`extract_params.py`](../../curated_biomodels/extract_params.py).
