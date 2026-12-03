# Detailed curated BioModels extraction

This folder contains an element-level extraction for curated BioModels, including directly annotated SBML elements, model references, parameter values, reaction kinetics, an inventory, and audit/workbook outputs. CSVs are orchestrated by [`curated_biomodels/detailed/extract_detailed_curated.py`](../../curated_biomodels/detailed/extract_detailed_curated.py) and written through [`detailed_export.py`](../../curated_biomodels/detailed/detailed_export.py).

The workbook is [`detailed_curated_model_elements_full.xlsx`](detailed_curated_model_elements_full.xlsx). [`extraction_readme.json`](extraction_readme.json) describes the extraction run, and [`model_audit.json`](model_audit.json) records per-model outcomes.

## CSV columns

### `annotated_elements.csv`

- `No.`: row number in the export.
- `Model`: BioModels identifier.
- `Element type`: SBML element category, such as species, reaction, or compartment.
- `Element ID`: SBML identifier for the element.
- `Element name`: element's display name, if available.
- `Compartment`: compartment containing the element, when applicable.
- `Qualifier`: RDF relationship type for the annotation.
- `Annotation IDs`: identifiers attached to the element.
- `Annotation URLs`: links to the referenced annotation resources.
- `Numerical property`: kind of numerical value recorded, such as initial amount or compartment size.
- `Numerical value`: original extracted number.
- `Unit`: original unit string.
- `Kinetic rate law`: reaction rate expression, when present.
- `Rate-law parameters`: parameter identifiers referenced by the rate expression.
- `Reactants`, `Products`, `Modifiers`: reaction participants grouped by role.
- `SBO term`: Systems Biology Ontology term attached to the element, if present.
- `Initial assignment`: SBML initial-assignment expression, if present.
- `Notes`: notes or extraction context.
- `SBML source URL`: source model file link.
- `Model page URL`: BioModels page link.

### `annotation_links.csv`

- `Model`: BioModels identifier.
- `Element type`, `Element ID`: the annotated SBML element.
- `Qualifier`: RDF relationship between element and annotation target.
- `Database`: annotation database or namespace.
- `Database ID`: identifier in that database.
- `Annotation URL`: link to the annotation target.
- `SBML source URL`: source model file link.

### `model_inventory.csv`

- `Model`: BioModels identifier.
- `Organism`, `Tissue`, `Process`: biological context from the model inventory.
- `Model type`: model classification, if available.
- `Download status`: result of retrieving and parsing the model.
- `Directly annotated elements`: number of elements carrying direct annotations.
- `Annotated species`, `Annotated reactions`: annotated species and reaction counts.
- `Total reactions`: total reactions found.
- `Total parameters`: total model and reaction parameter records.
- `Direct RDF links`: number of direct RDF annotation links.
- `SBML SHA256`: SHA-256 digest of the downloaded SBML source.
- `Error`: download or extraction error, if any.
- `SBML source URL`, `Model page URL`: source and repository links.

### `model_structure_counts.csv`

Generated separately by [`extract_curated_structure_counts.py`](../../curated_biomodels/detailed/extract_curated_structure_counts.py) to add curated BioModels structure counts without rewriting the existing detailed-curated exports. Run it from the repository root with `python curated_biomodels/detailed/extract_curated_structure_counts.py`.

- `Model`: BioModels identifier.
- `Total species`, `Total reactions`, `Total compartments`: counts summed across the parsed SBML documents in the model's OMEX archive.
- `Download status`: structure-count extraction result; `ok` for complete counts, `PARTIAL` when some archive documents could not be parsed, `NO_SBML` when no SBML document was found, or `CELLML` when the archive contains CellML instead.
- `Compartment status`: whether compartment counts were completely extracted. A failed compartment retry preserves previously extracted species/reaction counts and leaves this field as `ERROR`.
- `SBML files parsed`: archive members included in the counts.
- `Error`: archive or parser errors, when present.

Use only `ok` rows with a numeric compartment count for complete curated BioModels structure and annotation-coverage statistics. `PARTIAL` rows may contain counts from only some documents.

### `model_references.csv`

- `Model`: BioModels identifier.
- `Qualifier`: RDF qualifier for the model-level reference.
- `Database`: reference database or namespace.
- `Database ID`: publication/reference identifier.
- `URL`: reference link.
- `SBML source URL`: model file from which the reference was extracted.

### `parameters.csv`

- `Model`: BioModels identifier.
- `Scope`: whether the parameter is model-wide or reaction-scoped.
- `Reaction ID`: reaction identifier when the parameter belongs to a reaction.
- `Parameter ID`: parameter identifier.
- `Value`, `Units`: original numeric value and unit string.
- `Is directly RDF annotated`: whether the parameter has a direct RDF annotation.
- `Qualifiers`: RDF qualifiers attached to it.
- `Annotation IDs`: identifiers attached to it.
- `SBML source URL`: source model file.

### `reaction_kinetics.csv`

- `Model`: BioModels identifier.
- `Reaction ID`, `Reaction name`: reaction identity.
- `Is directly RDF annotated`: whether the reaction itself has direct RDF annotations.
- `Reaction annotations`: annotations found on the reaction.
- `Reactants`, `Products`, `Modifiers`: reaction participants by role.
- `Kinetic formula`: rate expression.
- `Rate-law parameters`: parameters referenced by the formula.
- `Kinetic MathML`: serialized mathematical expression.
- `SBML source URL`: source model file.

### Normalized exports

- [`annotated_elements_normalized.csv`](annotated_elements_normalized.csv): same columns as `annotated_elements.csv`, followed by `normalized_value`, `normalized_units`, and `conversion_status`.
- [`parameters_normalized.csv`](parameters_normalized.csv): same columns as `parameters.csv`, followed by `normalized_value`, `normalized_units`, and `conversion_status`.

No current tracked script producing these two exact normalized filenames was found. The detailed extraction producer writes the non-normalized tables listed above.
