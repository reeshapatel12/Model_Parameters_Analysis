# Data directory

This directory contains source inventories, intermediate tables, analysis summaries, and generated outputs from the model-analysis pipelines. Most files are CSV or JSON tables; some detailed extractions are also provided as Excel workbooks. Source data and generated tables may need to be refreshed by rerunning the corresponding scripts documented in the repository-level [README](../README.md).

## Subfolders

| Folder | Contents |
|---|---|
| [`analysis/`](analysis/) | Cross-database analyses. [`annotation_coverage/`](analysis/annotation_coverage/) contains per-model, per-database, and overall summaries of model-element annotation coverage and annotation namespaces. |
| [`curated/`](curated/) | Curated BioModels parameter, unit, species, and model-annotation outputs. `raw/` holds extracted parameters and model metadata; `processed/` contains normalized parameters; `statistics/` contains unit summaries and failed-model reports; `config/` stores default-unit choices; `annotations/` contains model- and species-level annotation tables and analyses. |
| [`detailed_cellml/`](detailed_cellml/) | Detailed CellML element annotations, quantified values and units, normalized tables, model audits, and an Excel workbook. |
| [`detailed_curated/`](detailed_curated/) | Detailed curated BioModels extraction, including annotated elements, parameters, reaction kinetics, references, model inventory and audit files, normalized tables, and an Excel workbook. |
| [`figures/`](figures/) | Generated visualizations, including annual model distributions and model-level annotation coverage. |
| [`jws/`](jws/) | JWS catalog and SBML extraction outputs: model inventory and references, annotated elements, parameters, reaction kinetics, normalized tables, audit files, and an Excel workbook. `sbml_cache/` stores downloaded source SBML files for reuse. |
| [`level1/`](level1/) | Database-level inventory inputs and summaries, including BioModels catalog and creation-date records, model counts, and year distributions. |
| [`level2/`](level2/) | Per-model metadata, metadata-field coverage, and annual model-level annotation summaries across databases. |
| [`physiome/`](physiome/) | CellML/Physiome parameter and metadata outputs. `raw/` contains extracted tables and supplemental source metadata; `processed/` contains normalized parameters; `statistics/` contains unit summaries and failed-model reports; `config/` stores default-unit choices. |
| [`vcell/`](vcell/) | VCell parameter and model-metadata outputs. `raw/` contains extracted tables; `processed/` contains normalized parameters; `statistics/` contains unit summaries and failed-model reports; `config/` stores default-unit choices. |

## Key summary files

- [`level1/database_counts.csv`](level1/database_counts.csv): database-level model, author, annotation, unit, and date summaries.
- [`level1/year_distributions.csv`](level1/year_distributions.csv): available model counts grouped by year and date basis.
- [`level2/model_metadata_by_model.csv`](level2/model_metadata_by_model.csv): per-model year, publication, author, model-level annotation, and model-type fields.
- [`level2/metadata_coverage.csv`](level2/metadata_coverage.csv): per-database counts and percentages for available Level 2 fields.
- [`level2/model_level_annotations_by_year.csv`](level2/model_level_annotations_by_year.csv): annual model-level annotation counts and percentages.

Date fields retain their source basis. In particular, CellML dates in the Level 1 and Level 2 summaries are PMR source-view file/revision dates, not confirmed original upload dates. Blank fields indicate unavailable data, not necessarily zero.
