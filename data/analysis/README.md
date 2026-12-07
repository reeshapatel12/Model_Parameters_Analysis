# Cross-database analysis data

This folder contains derived tables and reports that compare model metadata, publication records, and annotation coverage across the source databases. These are analysis outputs, not source-of-record inventories; they reflect the inputs available when each producer was run.

## Producers, sources, and outputs

### Annotation coverage

[`analysis/annotation_analysis.ipynb`](../../analysis/annotation_analysis.ipynb) compares annotation availability and element-level coverage across databases.

**Sources (inputs)**

- Source model inventories, annotated-element/annotation-link tables, complete element inventories, and the detailed CellML audit under [`../`](../README.md); the notebook selects the available inputs and records their row counts.

**Outputs**

- [`annotation_coverage/annotated_element_counts_by_database.csv`](annotation_coverage/annotated_element_counts_by_database.csv) — Annotated elements by type and database.
- [`annotation_coverage/annotation_coverage_by_model.csv`](annotation_coverage/annotation_coverage_by_model.csv) — Per-model element counts and coverage percentages.
- [`annotation_coverage/annotation_coverage_summary.csv`](annotation_coverage/annotation_coverage_summary.csv) — Mean and median coverage by database and element type.
- [`annotation_coverage/annotation_namespace_counts.csv`](annotation_coverage/annotation_namespace_counts.csv) — Annotation link counts by namespace and database.
- [`annotation_coverage/cellml_variable_coverage_by_model.csv`](annotation_coverage/cellml_variable_coverage_by_model.csv) — Per-model CellML variable coverage.
- [`annotation_coverage/input_table_row_counts.csv`](annotation_coverage/input_table_row_counts.csv) — Model and annotation row counts for input tables.
- [`annotation_coverage/models_with_annotations_by_database.csv`](annotation_coverage/models_with_annotations_by_database.csv) — Models with and without annotations by source database.
- [`annotation_coverage/overall_database_coverage.csv`](annotation_coverage/overall_database_coverage.csv) — Aggregate species, reaction, and compartment coverage.
- [`annotation_coverage/taxonomy_uniprot_kegg_by_database.csv`](annotation_coverage/taxonomy_uniprot_kegg_by_database.csv) — Taxonomy, UniProt, and KEGG coverage by database.
- [`annotation_coverage/taxonomy_uniprot_kegg_by_model_id.csv`](annotation_coverage/taxonomy_uniprot_kegg_by_model_id.csv) — Per-model annotation associations for those three categories.
- [`annotation_coverage/taxonomy_uniprot_kegg_model_summary.csv`](annotation_coverage/taxonomy_uniprot_kegg_model_summary.csv) — Per-model counts and distinct identifiers by category.
- See [`annotation_coverage/README.md`](annotation_coverage/README.md) for definitions and detailed column descriptions.

### Publication overlap and identity review

[`analysis/identify_cross_database_publication_matches.py`](../../analysis/identify_cross_database_publication_matches.py) compares publication and model evidence across the source databases.

**Sources (inputs)**

- [`../level2/model_metadata_by_model.csv`](../level2/model_metadata_by_model.csv), source-specific model metadata tables, detailed inventories, structure counts, and reaction kinetics under [`../`](../README.md). The exact tables and evidence fields are listed in [`publication_overlap/README.md`](publication_overlap/README.md).
- [`publication_overlap/model_identity_decisions.csv`](publication_overlap/model_identity_decisions.csv) — Existing reviewer decisions, preserved and updated by each run.

**Outputs**

- Candidate-pair, group, database-pair, identity-review, and summary CSVs under [`publication_overlap/README.md`](publication_overlap/README.md), which lists every report and explains its role.

### Other analysis outputs

- [`analysis/optimized_cross_database_matching.py`](../../analysis/optimized_cross_database_matching.py) compares models using publication identifiers, title, and year.

  **Sources (inputs):** [`../curated/raw/models_metadata.csv`](../curated/raw/models_metadata.csv), [`../physiome/raw/models_metadata.csv`](../physiome/raw/models_metadata.csv), [`../jws/online_model_metadata.csv`](../jws/online_model_metadata.csv), and [`../vcell/raw/models_metadata.csv`](../vcell/raw/models_metadata.csv).

  **Output:** [`optimized_cross_database_matches.csv`](./optimized_cross_database_matches.csv) — Candidate matches and matching evidence.

- [`analysis/publication_analysis.py`](../../analysis/publication_analysis.py) extracts publication and repository links from model metadata.

  **Sources (inputs):** [`../curated/raw/models_metadata.csv`](../curated/raw/models_metadata.csv), [`../physiome/raw/models_metadata.csv`](../physiome/raw/models_metadata.csv), [`../jws/online_model_metadata.csv`](../jws/online_model_metadata.csv), and [`../vcell/raw/models_metadata.csv`](../vcell/raw/models_metadata.csv).

  **Output:** [`publication_analysis.json`](./publication_analysis.json) — Publications grouped with related models, authors, databases, and repositories.

- [`COMPREHENSIVE_MATCHING_REPORT.md`](./COMPREHENSIVE_MATCHING_REPORT.md) is a human-readable report of a comprehensive matching run; its counts and findings describe the inputs at the time it was prepared.

The root [README](../../README.md) explains the broader analysis methods and interpretation cautions.

## Files and folders

- [`README.md`](./README.md) — Describes this folder's derived analysis outputs and producers.
- [`COMPREHENSIVE_MATCHING_REPORT.md`](./COMPREHENSIVE_MATCHING_REPORT.md) — Narrative results and methodology from a comprehensive cross-database matching run.
- [`optimized_cross_database_matches.csv`](./optimized_cross_database_matches.csv) — Candidate matches produced by the optimized cross-database matcher.
- [`publication_analysis.json`](./publication_analysis.json) — Publication-level aggregation across model metadata sources.
- [`annotation_coverage/`](./annotation_coverage/README.md) — Annotation coverage tables and their column guide.
- [`publication_overlap/`](./publication_overlap/README.md) — Publication-match and model-identity reports, including the review-decision workflow.
