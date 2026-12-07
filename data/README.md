# Data directory

This directory contains source inventories, intermediate tables, cross-database analyses, reports, and generated figures from the model-analysis pipelines. Dataset-specific READMEs describe table meanings, source limitations, and the scripts or notebooks that produced each output. Generated values reflect the state of their source inputs when the relevant pipeline was run.

## Subfolder guides

- [`analysis/`](analysis/README.md): cross-database analyses and reports, including [`annotation_coverage/`](analysis/annotation_coverage/README.md) and [`publication_overlap/`](analysis/publication_overlap/README.md).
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

## How data is produced

The source-specific extraction scripts live outside this folder: for example, [`jws_models/`](../jws_models/README.md), [`curated_biomodels/`](../curated_biomodels/), [`cellml_models/`](../cellml_models/), and [`vcell_models/`](../vcell_models/). They write source inventories and parameter or annotation tables into the corresponding subfolders here. Shared analysis scripts and notebooks in [`analysis/`](../analysis/) and the Level 1/Level 2 workflows combine those data into summaries; the repository [README](../README.md) documents how to run the workflows.

## Files and folders

- [`README.md`](README.md) — This directory guide.
- [`.DS_Store`](.DS_Store) — macOS Finder metadata; not an analysis input.
- [`analysis/`](analysis/README.md) — Combined analysis tables and reports; its nested README files inventory the outputs by analysis.
- [`curated/`](curated/README.md) — Curated BioModels data and subfolder guides.
- [`detailed_cellml/`](detailed_cellml/README.md) — Detailed CellML extraction outputs.
- [`detailed_curated/`](detailed_curated/README.md) — Detailed curated BioModels extraction outputs.
- [`detailed_vcell/`](detailed_vcell/README.md) — Detailed VCell extraction outputs.
- [`figures/`](figures/README.md) — Generated plots.
- [`jws/`](jws/README.md) — JWS extraction, metadata, and normalized outputs.
- [`level1/`](level1/README.md) — Database-level inventory and year summaries.
- [`level2/`](level2/README.md) — Model metadata and annual coverage summaries.
- [`physiome/`](physiome/README.md) — Physiome/CellML tables and subfolder guides.
- [`vcell/`](vcell/README.md) — VCell tables and subfolder guides.

## Common interpretation notes

- Blank metadata and coverage fields mean the source information was unavailable or not checked; do not automatically interpret them as zero.
- Normalized data retains source values/units where applicable. Check each folder guide for the conversion status and any exclusions.
- Date columns retain their source basis. In particular, CellML year values use PMR source-view file/revision dates, not confirmed original upload dates.
- Run pipeline commands from the repository root. The [repository README](../README.md) describes the extraction and analysis workflows.
