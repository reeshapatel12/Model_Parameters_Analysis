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

## CSV headers and producers

The descriptions below follow the CSV header names and order. The producer is the current in-repository script or notebook that writes the file. Some detailed legacy CSVs are present without a matching current producer; these are identified as such rather than attributed to a different script.

### `analysis/annotation_coverage/`

All tables in this folder are written by the [`annotation_analysis.ipynb`](../analysis/annotation_analysis.ipynb) notebook.

- [`annotated_element_counts_by_database.csv`](analysis/annotation_coverage/annotated_element_counts_by_database.csv) — `Element type` (species, reaction, or compartment category); `annotated_elements` (number of annotated elements); `database` (source database).
- [`annotation_coverage_by_model.csv`](analysis/annotation_coverage/annotation_coverage_by_model.csv) — `model_id` (model identifier); `Organism`, `Tissue`, `Process`, `Model type`, `Download status` (model inventory metadata); `Directly annotated elements`, `Annotated species`, `Annotated reactions`, `Total reactions`, `Total parameters`, `Direct RDF links` (inventory values); `SBML SHA256` (source checksum); `Error` (extraction error, if any); `SBML source URL`, `Model page URL` (source links); `total_species`, `total_compartments`, `total_reactions` (element totals); `annotated_species`, `annotated_reactions`, `annotated_compartments` (annotated element counts); `species_coverage_pct`, `reaction_coverage_pct`, `compartment_coverage_pct` (per-model annotation percentages); `database` (source); `Total species`, `Total compartments`, `Annotated compartments` (additional inventory counts retained from the source table).
- [`annotation_coverage_summary.csv`](analysis/annotation_coverage/annotation_coverage_summary.csv) — `database` (source); `element_type` (species, reaction, or compartment); `models` (models assessed); `mean_per_model_pct`, `median_per_model_pct` (summary of per-model coverage percentages).
- [`annotation_namespace_counts.csv`](analysis/annotation_coverage/annotation_namespace_counts.csv) — `namespace` (annotation identifier namespace); `count` (number of annotation associations); `database` (source).
- [`cellml_variable_coverage_by_model.csv`](analysis/annotation_coverage/cellml_variable_coverage_by_model.csv) — `Model ID` (CellML model identifier); `CellML model` (model name); `total_components`, `audit_annotated_components`, `total_variables`, `audit_annotated_variables` (audit inventory totals); `annotated_components`, `annotated_variables` (counts in the annotation extraction); `coverage_pct` (annotated variables divided by total variables, as a percentage).
- [`input_table_row_counts.csv`](analysis/annotation_coverage/input_table_row_counts.csv) — `database` (source); `models` (models represented in the input); `annotation rows` (input annotation records).
- [`models_with_annotations_by_database.csv`](analysis/annotation_coverage/models_with_annotations_by_database.csv) — `database`; `models_extracted`; `models_with_annotations`; `annotation_%` (percentage with annotations); `models_without_annotations`.
- [`overall_database_coverage.csv`](analysis/annotation_coverage/overall_database_coverage.csv) — `database`; `total_species`, `annotated_species`, `species_coverage_pct`; `total_reactions`, `annotated_reactions`, `reactions_coverage_pct`; `total_compartments`, `annotated_compartments`, `compartments_coverage_pct`.
- [`taxonomy_uniprot_kegg_by_database.csv`](analysis/annotation_coverage/taxonomy_uniprot_kegg_by_database.csv) — `database`; `category` (Taxonomy, UniProt, or KEGG); `annotation_associations` (association count); `distinct_annotation_ids`; `models_with_annotations`; `models_with_annotations_pct`.
- [`taxonomy_uniprot_kegg_by_model_id.csv`](analysis/annotation_coverage/taxonomy_uniprot_kegg_by_model_id.csv) — `database`; `model_id`; `category`; `annotation_id`; `association_count` (number of associations for the ID in that model).
- [`taxonomy_uniprot_kegg_model_summary.csv`](analysis/annotation_coverage/taxonomy_uniprot_kegg_model_summary.csv) — `database`; `model_id`; `category`; `annotation_associations`; `distinct_annotation_ids` (per-model/category totals).

### `curated/`

#### Raw and processed parameter tables

- [`raw/models_metadata.csv`](curated/raw/models_metadata.csv) — `model_id`, `model_name`, `organism`, `authors` (model identity and creator metadata); `publication_id`, `publication_title`, `journal`, `publication_year`, `publication_url` (publication details); `description` (model notes/description, including source annotations); `cell_type`, `tissue`, `disease`, `pathway`, `modeling_approach`, `model_type`, `model_format` (biological/model attributes); `submission_id`, `submitter`, `tags` (submission and repository metadata). Generated by [`extract_params.py`](../curated_biomodels/extract_params.py).
- [`raw/parameters_raw.csv`](curated/raw/parameters_raw.csv) — `model_id`, `model_name`, `organism`, `authors`, `publication_id`, `publication_title`, `cell_type`, `tissue`, `disease`, `pathway`, `modeling_approach`, `model_type`, `model_format` (model context); `record_type` (kind of extracted value, e.g. time unit, compartment, species, parameter); `parameter_id`, `parameter_name`, `value`, `units`, `compartment`, `reaction_id`, `sbml_file` (element/value provenance); `curated` (curation flag). Generated by [`extract_params.py`](../curated_biomodels/extract_params.py).
- [`processed/parameters_normalized.csv`](curated/processed/parameters_normalized.csv) — all raw parameter columns plus `normalized_value`, `normalized_units`, and `conversion_status`. The current [`normalize_params.py`](../curated_biomodels/normalize_params.py) initializes these fields as blank/not attempted rather than performing conversions.

#### Unit statistics

- [`statistics/failed_models.csv`](curated/statistics/failed_models.csv) — `model_id` (model identifier); `stage` (processing stage); `details` (failure or exclusion reason). Generated by [`analyze_units.py`](../curated_biomodels/analyze_units.py).
- [`statistics/unit_frequency.csv`](curated/statistics/unit_frequency.csv) — `record_type` (value/element category); `units` (observed unit string); `count` (frequency). Generated by [`analyze_units.py`](../curated_biomodels/analyze_units.py).
- [`statistics/modal_units.csv`](curated/statistics/modal_units.csv) — `dimensionality` (physical dimension); `most_common_unit` (selected modal unit); `count` (observations of that unit). Generated by [`analyze_units.py`](../curated_biomodels/analyze_units.py), using [`common.py`](../unit_normalization/common.py).

#### Model and species annotations

- [`annotations/curated_biomodel_annotations.csv`](curated/annotations/curated_biomodel_annotations.csv) — `database`, `biomodel_id`, `biomodel_name` (model identity); `go`, `taxonomy`, `mamo` (model-level ontology identifiers). Generated by [`extract_curated_biomodel_annotations.py`](../curated_biomodels/annotations/extract_curated_biomodel_annotations.py).
- [`annotations/curated_biomodel_annotation_statistics.csv`](curated/annotations/curated_biomodel_annotation_statistics.csv) — `category` (GO, taxonomy, or MAMO); `term` (identifier or no-term category); `model_count`. Generated by [`analyze_curated_biomodel_annotations.py`](../curated_biomodels/annotations/analyze_curated_biomodel_annotations.py).
- [`annotations/species_raw.csv`](curated/annotations/species_raw.csv) — `Database`, `Biomodel_id` (source/model identifiers); `species_id`, `species_name`, `organism`; `notes`; `species_annotations` (species annotation identifiers); `initial_value`, `units`. Generated by [`extract_curated_species.py`](../curated_biomodels/species/extract_curated_species.py).
- [`annotations/species_processed.csv`](curated/annotations/species_processed.csv) — the species fields above plus `normalized_value`, `normalized_units`, `conversion_status`; contains species with parseable mole-dimension units, converted to moles. Generated by [`process_curated_species.py`](../curated_biomodels/species/process_curated_species.py).
- [`annotations/species_processed_normalized.csv`](curated/annotations/species_processed_normalized.csv) — headers match `species_processed.csv` (species identity, annotation, original and normalized value/unit, and conversion status). No current tracked script producing this exact filename was found.
- [`annotations/species_annotation_statistics.csv`](curated/annotations/species_annotation_statistics.csv) — `namespace` (annotation namespace); `annotation` (identifier or missing-data category); `species_count`. Generated by [`analyze_curated_species_annotations.py`](../curated_biomodels/species/analyze_curated_species_annotations.py).
- [`annotations/species_uniprot_P26696.csv`](curated/annotations/species_uniprot_P26696.csv) — `Database`, `Biomodel_id`, `species_id`, `species_name`, `organism`, `notes`, `species_annotations`, `initial_value`, `units` (species identity, source annotation, and initial value). No current tracked script producing this exact filename was found.
- [`annotations/top_taxonomy_uniprot_value_distribution.csv`](curated/annotations/top_taxonomy_uniprot_value_distribution.csv) — `taxonomy`, `uniprot` (selected annotation pair); `combination_species_count`; `model_count`; `initial_value` (observed value); `species_count` (frequency of that value); `units` (unit strings and their frequencies). Generated by [`analyze_curated_taxonomy_uniprot_values.py`](../curated_biomodels/species/analyze_curated_taxonomy_uniprot_values.py).

### `detailed_cellml/`

The four extraction tables are generated by [`extract_all_cellml_annotations.py`](../cellml_models/detailed/extract_all_cellml_annotations.py) via [`cellml_detail_export.py`](../cellml_models/detailed/cellml_detail_export.py). The normalized tables are generated by [`normalize_physiome_params.py`](../cellml_models/normalize_physiome_params.py).

- [`cellml_annotations_values.csv`](detailed_cellml/cellml_annotations_values.csv) — `CellML model`, `Annotated model element`, `Element type` (model/component/variable identity); `Database`, `Database ID`, `Annotation link`, `Annotation relation` (annotation target and relation); `Numerical value`, `CellML units`, `Value status`, `Biological interpretation`, `Value resolution / caution` (value and interpretation); `Annotation source`, `Numerical value evidence` (provenance).
- [`cellml_annotations_values_normalized.csv`](detailed_cellml/cellml_annotations_values_normalized.csv) — the annotation/value columns above plus `normalized_value`, `normalized_units`, `conversion_status`.
- [`cellml_element_inventory.csv`](detailed_cellml/cellml_element_inventory.csv) — `Model ID`, `CellML model`, `Element type`, `Element ID`, `Element name`, `Component` (model element identity/location); `CellML units`, `Initial value`; `Annotation IDs`, `Annotation relations`, `Is directly annotated`; `Source file`.
- [`cellml_model_audit.csv`](detailed_cellml/cellml_model_audit.csv) — `Model ID`, `CellML model`, `Workspace`, `Revision`, `Source file`, `Exposure IDs` (source identity); `Status`; `Total components`, `Annotated components`, `Total variables`, `Annotated variables`, `Annotated elements`, `Annotation links`, `Quantified elements` (extraction counts); `Error`.
- [`cellml_quantified_elements.csv`](detailed_cellml/cellml_quantified_elements.csv) — `CellML model`, `Element`, `Numerical value`, `CellML units`, `Value provenance`, `Notes`, `Value evidence`.
- [`cellml_quantified_elements_normalized.csv`](detailed_cellml/cellml_quantified_elements_normalized.csv) — the quantified-element columns above plus `normalized_value`, `normalized_units`, `conversion_status`.

### `detailed_curated/`

The raw detailed tables are orchestrated by [`extract_detailed_curated.py`](../curated_biomodels/detailed/extract_detailed_curated.py) and written through [`detailed_export.py`](../curated_biomodels/detailed/detailed_export.py).

- [`annotated_elements.csv`](detailed_curated/annotated_elements.csv) — `No.` (row number); `Model`; `Element type`, `Element ID`, `Element name`, `Compartment` (element identity/location); `Qualifier`, `Annotation IDs`, `Annotation URLs`; `Numerical property`, `Numerical value`, `Unit`; `Kinetic rate law`, `Rate-law parameters`, `Reactants`, `Products`, `Modifiers`, `SBO term`, `Initial assignment`, `Notes`; `SBML source URL`, `Model page URL`.
- [`annotation_links.csv`](detailed_curated/annotation_links.csv) — `Model`, `Element type`, `Element ID`; `Qualifier`; `Database`, `Database ID` (annotation resource); `Annotation URL`, `SBML source URL`.
- [`model_inventory.csv`](detailed_curated/model_inventory.csv) — `Model`, `Organism`, `Tissue`, `Process`, `Model type`, `Download status`; `Directly annotated elements`, `Annotated species`, `Annotated reactions`, `Total reactions`, `Total parameters`, `Direct RDF links` (inventory and counts); `SBML SHA256`, `Error`, `SBML source URL`, `Model page URL`.
- [`model_references.csv`](detailed_curated/model_references.csv) — `Model`, `Qualifier`, `Database`, `Database ID`, `URL`, `SBML source URL` (model-level reference and source).
- [`parameters.csv`](detailed_curated/parameters.csv) — `Model`, `Scope` (model or reaction scope), `Reaction ID`, `Parameter ID`, `Value`, `Units`, `Is directly RDF annotated`, `Qualifiers`, `Annotation IDs`, `SBML source URL`.
- [`reaction_kinetics.csv`](detailed_curated/reaction_kinetics.csv) — `Model`, `Reaction ID`, `Reaction name`, `Is directly RDF annotated`, `Reaction annotations`, `Reactants`, `Products`, `Modifiers`, `Kinetic formula`, `Rate-law parameters`, `Kinetic MathML`, `SBML source URL`.
- [`annotated_elements_normalized.csv`](detailed_curated/annotated_elements_normalized.csv) — the `annotated_elements.csv` columns plus `normalized_value`, `normalized_units`, `conversion_status`. No current tracked script producing this exact filename was found.
- [`parameters_normalized.csv`](detailed_curated/parameters_normalized.csv) — the `parameters.csv` columns plus `normalized_value`, `normalized_units`, `conversion_status`. No current tracked script producing this exact filename was found.

### `jws/`

Raw extraction tables are orchestrated by [`jws_full_extraction.py`](../jws_models/jws_full_extraction.py) and written by [`jws_export.py`](../jws_models/jws_export.py). The normalized tables and modal units are generated by [`normalize_jws_values.py`](../jws_models/normalize_jws_values.py).

- [`annotated_elements.csv`](jws/annotated_elements.csv) — same detailed element schema as [`detailed_curated/annotated_elements.csv`](detailed_curated/annotated_elements.csv): row number, model and element identity/location, annotation qualifiers/IDs/URLs, numerical property/value/unit, reaction kinetics/participants, SBO term, initial assignment, notes, and source URLs.
- [`annotated_elements_normalized.csv`](jws/annotated_elements_normalized.csv) — the annotated-element columns plus `normalized_value`, `normalized_units`, `conversion_status`.
- [`annotation_links.csv`](jws/annotation_links.csv) — same annotation-link schema as [`detailed_curated/annotation_links.csv`](detailed_curated/annotation_links.csv).
- [`complete_element_inventory.csv`](jws/complete_element_inventory.csv) — `Model`, `Element type`, `Element ID`, `Element name`, `Compartment`, `Annotation IDs`, `Annotation URLs`, `Is directly annotated`, `SBML source URL` (all inventoried elements, including unannotated ones).
- [`model_inventory.csv`](jws/model_inventory.csv) — `Model`, `Organism`, `Tissue`, `Process`, `Model type`, `Download status`; `Directly annotated elements`, `Annotated species`, `Total species`, `Annotated reactions`, `Total reactions`, `Total compartments`, `Annotated compartments`, `Total parameters`, `Direct RDF links`; `SBML SHA256`, `Error`, `SBML source URL`, `Model page URL`.
- [`model_references.csv`](jws/model_references.csv) — same model-reference schema as [`detailed_curated/model_references.csv`](detailed_curated/model_references.csv).
- [`parameters.csv`](jws/parameters.csv) — same parameter schema as [`detailed_curated/parameters.csv`](detailed_curated/parameters.csv).
- [`parameters_normalized.csv`](jws/parameters_normalized.csv) — the parameter columns plus `normalized_value`, `normalized_units`, `conversion_status`.
- [`reaction_kinetics.csv`](jws/reaction_kinetics.csv) — same reaction-kinetics schema as [`detailed_curated/reaction_kinetics.csv`](detailed_curated/reaction_kinetics.csv).
- [`modal_units.csv`](jws/modal_units.csv) — `dimensionality`, `most_common_unit`, `count` (selected unit by physical dimension).

### `level1/`

- [`biomodels_site_inventory.csv`](level1/biomodels_site_inventory.csv) — `model_id`, `model_origin` (curated/uncurated/autogenerated), `model_name`, `site_submission_date`, `site_last_modified`. Generated by [`fetch_biomodels_catalog.py`](../level1_database_overview/fetch_biomodels_catalog.py).
- [`bmdb_curated_created_dates.csv`](level1/bmdb_curated_created_dates.csv) — `model_id`, `model_name`, `site_submission_date`, `dcterms_created`, `date_source`, `xml_file`, `archive_file`, `model_archive_url`, `status` (curated model date evidence and extraction outcome). Generated by [`extract_bmdb_created_dates.py`](../level1_database_overview/extract_bmdb_created_dates.py).
- [`database_counts.csv`](level1/database_counts.csv) — `database`, `models`, `authors`, `models_with_author_metadata`, `author_source`; `models_with_annotations`, `annotation_denominator`, `models_with_annotations_pct`, `annotation_pct_of_assessed_models`, `annotation_assessment_coverage_pct`, `annotation_source`; `models_with_units`, `models_with_units_pct`, `unit_source`; `models_with_dcterms_created`, `models_with_source_view_file_date`, `last_dcterms_created`, `latest_model_date`, `latest_model_date_basis`, `year_distribution` (where to find year-grouped counts). Generated by [`summarize_counts.py`](../level1_database_overview/summarize_counts.py).
- [`year_distributions.csv`](level1/year_distributions.csv) — `database`, `model_origin`, `year_basis`, `year`, `models`; coverage rows use `year=dated` and `models=dated/total`. Generated by [`summarize_years.py`](../level1_database_overview/summarize_years.py).

### `level2/`

All three files are generated by [`summarize_metadata.py`](../level2_model_metadata/summarize_metadata.py).

- [`model_metadata_by_model.csv`](level2/model_metadata_by_model.csv) — `database`, `model_id`; `model_year`, `model_year_basis`; `publication_year`, `publication_ids`, `publication_title`, `has_publication`; `author_list`, `author_source`, `has_author`; `model_level_annotation_terms`, `annotation_source`, `has_model_level_annotation`; `model_type`, `model_type_class`, `has_model_type_metadata`, `type_source`.
- [`metadata_coverage.csv`](level2/metadata_coverage.csv) — `database`, `metadata_field`, `total_models`, `models_with_field`, `pct_of_models`, `models_assessed`, `pct_of_assessed`, `source`, `notes`.
- [`model_level_annotations_by_year.csv`](level2/model_level_annotations_by_year.csv) — `database`, `year_basis`, `year`, `models`, `models_with_model_level_annotations`, `annotated_pct`.

### `physiome/`

- [`raw/models_metadata.csv`](physiome/raw/models_metadata.csv) — `model_id`, `source_database`, `model_collection`, `curated`, `model_name`, `organism`, `authors`, `publication_id`, `publication_title`, `cell_type`, `tissue`, `disease`, `pathway`, `modeling_approach`, `model_type`, `model_format` (model identity/context); `workspace_id`, `revision_id`, `source_file`, `exposure_id`, `repository_url` (PMR provenance); `encoded_by`, `description`, `citation`. Generated by [`extract_physiome_params.py`](../cellml_models/extract_physiome_params.py).
- [`raw/parameters_raw.csv`](physiome/raw/parameters_raw.csv) — `model_id`, `source_database`, `model_collection`, `curated`, `model_name`, `organism`, `authors`, `publication_id`, `publication_title`, `cell_type`, `tissue`, `disease`, `pathway`, `modeling_approach`, `model_type`, `model_format` (model context); `record_type`, `parameter_id`, `parameter_name`, `value`, `units`, `compartment`, `reaction_id`, `sbml_file` (extracted value and element); `source_file`, `workspace_id`, `exposure_id`, `repository_url` (source provenance). Generated by [`extract_physiome_params.py`](../cellml_models/extract_physiome_params.py).
- [`raw/cellml_source_metadata.csv`](physiome/raw/cellml_source_metadata.csv) — `model_id`, `workspace_id`, `revision_id`, `source_file`, `relative_source_file` (CellML source identity); `authors`, `author_source`, `author_status`, `author_source_url`, `author_error` (creator extraction); `source_view_file_date`, `date_source`, `date_status`, `date_source_url`, `date_error` (PMR file-date extraction). Generated by [`enrich_physiome_metadata.py`](../cellml_models/enrich_physiome_metadata.py).
- [`processed/parameters_normalized.csv`](physiome/processed/parameters_normalized.csv) — all `raw/parameters_raw.csv` columns plus `normalized_value`, `normalized_units`, `conversion_status`. Generated by [`normalize_physiome_params.py`](../cellml_models/normalize_physiome_params.py).
- [`statistics/failed_models.csv`](physiome/statistics/failed_models.csv) — `model_id`, `stage`, `details` (model processing outcome). Generated by [`analyze_physiome_units.py`](../cellml_models/analyze_physiome_units.py).
- [`statistics/unit_frequency.csv`](physiome/statistics/unit_frequency.csv) — `record_type`, `units`, `count` (unit frequency by extracted record type). Generated by [`analyze_physiome_units.py`](../cellml_models/analyze_physiome_units.py).
- [`statistics/modal_units.csv`](physiome/statistics/modal_units.csv) — `dimensionality`, `most_common_unit`, `count` (normalization target and supporting observations). Generated by [`normalize_physiome_params.py`](../cellml_models/normalize_physiome_params.py), using [`common.py`](../unit_normalization/common.py).

### `vcell/`

- [`raw/models_metadata.csv`](vcell/raw/models_metadata.csv) — `model_id`, `source_database`, `model_collection`, `curated`, `model_name`, `owner_name`, `owner_key`, `privacy`, `saved_date`, `branch_id`, `model_key` (VCell model/repository fields); `authors`, `publication_id`, `publication_title`, `pubmed_id`, `doi`, `publication_year`, `citation`, `publication_url`, `annotation` (author, publication, and annotation metadata). Generated by [`extract_vcell_params.py`](../vcell_models/extract_vcell_params.py).
- [`raw/parameters_raw.csv`](vcell/raw/parameters_raw.csv) — `model_id`, `source_database`, `model_collection`, `curated`, `model_name`, `organism`, `authors`, `publication_id`, `publication_title`, `cell_type`, `tissue`, `disease`, `pathway`, `modeling_approach`, `model_type`, `model_format` (model context); `record_type`, `parameter_id`, `parameter_name`, `value`, `units`, `compartment`, `reaction_id`, `sbml_file` (extracted value and element). Generated by [`extract_vcell_params.py`](../vcell_models/extract_vcell_params.py).
- [`processed/parameters_normalized.csv`](vcell/processed/parameters_normalized.csv) — all `raw/parameters_raw.csv` columns plus `normalized_value`, `normalized_units`, `conversion_status`. Generated by [`normalize_vcell_params.py`](../vcell_models/normalize_vcell_params.py).
- [`statistics/failed_models.csv`](vcell/statistics/failed_models.csv) — `model_id`, `stage`, `details` (model processing outcome). Generated by [`analyze_vcell_units.py`](../vcell_models/analyze_vcell_units.py).
- [`statistics/unit_frequency.csv`](vcell/statistics/unit_frequency.csv) — `record_type`, `units`, `count` (unit frequency by extracted record type). Generated by [`analyze_vcell_units.py`](../vcell_models/analyze_vcell_units.py).
