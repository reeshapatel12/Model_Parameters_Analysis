# Annotation coverage tables

These cross-database summaries are written by [`analysis/annotation_analysis.ipynb`](../../../analysis/annotation_analysis.ipynb). The notebook reads the currently available model inventories, element inventories, annotations, and CellML audit results. Counts and percentages are limited to the input records represented in those tables.

## CSV columns

### `annotated_element_counts_by_database.csv`

- `Element type`: kind of SBML element, such as species, reaction, or compartment.
- `annotated_elements`: number of annotated elements of this type in the source.
- `database`: source repository label.

### `annotation_coverage_by_model.csv`

- `model_id`: repository identifier for the model.
- `Organism`: organism recorded in the source inventory.
- `Tissue`: tissue recorded in the source inventory.
- `Process`: biological process recorded in the source inventory.
- `Model type`: model type as recorded in the source inventory.
- `Download status`: result of obtaining/parsing the source model.
- `Directly annotated elements`: inventory's count of model elements with direct annotations.
- `Annotated species`: number of species with direct annotations, as reported by the inventory.
- `Annotated reactions`: number of reactions with direct annotations, as reported by the inventory.
- `Total reactions`: total number of reactions in the model inventory.
- `Total parameters`: total number of parameters in the model inventory.
- `Direct RDF links`: count of RDF links attached directly to model elements.
- `SBML SHA256`: SHA-256 digest of the downloaded SBML file, when available.
- `Error`: extraction or download error text, if any.
- `SBML source URL`: web address of the source SBML file.
- `Model page URL`: web address of the model's catalog page.
- `total_species`: number of species counted in the coverage analysis.
- `total_compartments`: number of compartments counted in the coverage analysis.
- `total_reactions`: number of reactions counted in the coverage analysis.
- `annotated_species`: number of species with at least one extracted annotation link.
- `annotated_reactions`: number of reactions with at least one extracted annotation link.
- `annotated_compartments`: number of compartments with at least one extracted annotation link.
- `species_coverage_pct`: annotated species divided by total species, multiplied by 100.
- `reaction_coverage_pct`: annotated reactions divided by total reactions, multiplied by 100.
- `compartment_coverage_pct`: annotated compartments divided by total compartments, multiplied by 100.
- `database`: source database label assigned during the analysis.
- `Total species`, `Total compartments`, `Annotated compartments`: additional inventory counts retained from the source table; capitalization distinguishes them from the analysis-created columns.

### `annotation_coverage_summary.csv`

- `database`: source database.
- `element_type`: species, reaction, or compartment.
- `models`: number of models with a calculated coverage value for this element type.
- `mean_per_model_pct`: arithmetic mean of the per-model coverage percentages.
- `median_per_model_pct`: median of the per-model coverage percentages.

### `annotation_namespace_counts.csv`

- `namespace`: annotation identifier namespace, such as an ontology or database prefix.
- `count`: number of annotation associations in that namespace.
- `database`: source database.

### `cellml_variable_coverage_by_model.csv`

- `Model ID`: CellML/Physiome model identifier.
- `CellML model`: model name or source-file label.
- `total_components`: number of components in the audit inventory.
- `audit_annotated_components`: number of components marked annotated by the audit.
- `total_variables`: number of variables in the audit inventory.
- `audit_annotated_variables`: number of variables marked annotated by the audit.
- `annotated_components`: number of components with annotations in the detailed extraction.
- `annotated_variables`: number of variables with annotations in the detailed extraction.
- `coverage_pct`: `annotated_variables` divided by `total_variables`, multiplied by 100.

### `input_table_row_counts.csv`

- `database`: source database represented by an input table.
- `models`: number of model records in that input.
- `annotation rows`: number of annotation records read from that input.

### `models_with_annotations_by_database.csv`

- `database`: source database.
- `models_extracted`: number of model records included in the comparison.
- `models_with_annotations`: number of those models with one or more annotation records.
- `annotation_%`: `models_with_annotations` divided by `models_extracted`, multiplied by 100.
- `models_without_annotations`: number of included models without annotation records.

### `overall_database_coverage.csv`

- `database`: source database.
- `total_species`, `total_reactions`, `total_compartments`: total number of each element type assessed.
- `annotated_species`, `annotated_reactions`, `annotated_compartments`: number of each element type with annotations.
- `species_coverage_pct`, `reactions_coverage_pct`, `compartments_coverage_pct`: annotated count divided by total count for that type, multiplied by 100.

### `taxonomy_uniprot_kegg_by_database.csv`

- `database`: source database.
- `category`: annotation family, either Taxonomy, UniProt, or KEGG.
- `annotation_associations`: number of annotation links in this category.
- `distinct_annotation_ids`: number of unique identifiers in this category.
- `models_with_annotations`: number of models with at least one identifier in this category.
- `models_with_annotations_pct`: models with annotations divided by models assessed, multiplied by 100.

### `taxonomy_uniprot_kegg_by_model_id.csv`

- `database`: source database.
- `model_id`: repository identifier for the model.
- `category`: Taxonomy, UniProt, or KEGG annotation family.
- `annotation_id`: identifier assigned to the model.
- `association_count`: number of links/associations to this identifier for the model.

### `taxonomy_uniprot_kegg_model_summary.csv`

- `database`: source database.
- `model_id`: repository identifier for the model.
- `category`: Taxonomy, UniProt, or KEGG annotation family.
- `annotation_associations`: total number of annotation links in this category for the model.
- `distinct_annotation_ids`: number of unique identifiers in this category for the model.
