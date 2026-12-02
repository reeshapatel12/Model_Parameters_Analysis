# Data directory

This directory contains source inventories, intermediate tables, analysis summaries, and generated outputs from the model-analysis pipelines. Each subfolder has its own README describing its contents, CSV column meanings, and producing script or notebook.

## Subfolder guides

- [`analysis/`](analysis/README.md): cross-database annotation analysis; includes a guide for [`annotation_coverage/`](analysis/annotation_coverage/README.md).
- [`curated/`](curated/README.md): curated BioModels tables, with separate guides for [`annotations/`](curated/annotations/README.md), [`config/`](curated/config/README.md), [`processed/`](curated/processed/README.md), [`raw/`](curated/raw/README.md), and [`statistics/`](curated/statistics/README.md).
- [`detailed_cellml/`](detailed_cellml/README.md): detailed CellML annotations, values, units, and audit data.
- [`detailed_curated/`](detailed_curated/README.md): detailed curated BioModels element and reaction data.
- [`detailed_vcell/`](detailed_vcell/README.md): detailed VCell SBML annotations, elements, reactions, and linked publications.
- [`figures/`](figures/README.md): generated annual model and annotation charts.
- [`jws/`](jws/README.md): JWS inventory, annotation, parameter, and kinetics outputs.
- [`level1/`](level1/README.md): database inventory counts and model-year distributions.
- [`level2/`](level2/README.md): per-model metadata, annual model-level annotation coverage, and VCell statistics by saved-date year.
- [`physiome/`](physiome/README.md): CellML/Physiome data, with guides for [`config/`](physiome/config/README.md), [`processed/`](physiome/processed/README.md), [`raw/`](physiome/raw/README.md), and [`statistics/`](physiome/statistics/README.md).
- [`vcell/`](vcell/README.md): VCell data, with guides for [`config/`](vcell/config/README.md), [`processed/`](vcell/processed/README.md), [`raw/`](vcell/raw/README.md), and [`statistics/`](vcell/statistics/README.md).

## Common interpretation notes

- Blank metadata and coverage fields mean the source information was unavailable or not checked; do not automatically interpret them as zero.
- Normalized data retains source values/units where applicable. Check each folder guide for the conversion status and any exclusions.
- Date columns retain their source basis. In particular, CellML year values use PMR source-view file/revision dates, not confirmed original upload dates.
- Run pipeline commands from the repository root. The [repository README](../README.md) describes the extraction and analysis workflows.
