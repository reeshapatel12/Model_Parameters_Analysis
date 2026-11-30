# VCell data

This folder contains metadata and parameter records extracted from public VCell models, plus normalized values and unit-analysis outputs.

- [`raw/`](raw/README.md): model metadata and original parameter records.
- [`processed/`](processed/README.md): parameter records with values converted to modal units.
- [`statistics/`](statistics/README.md): unit frequencies, summaries, and failed-model details.
- [`config/`](config/README.md): selected default units used by the pipeline.

The extractor is [`vcell_models/extract_vcell_params.py`](../../vcell_models/extract_vcell_params.py); each subfolder README names the producer of its files.
