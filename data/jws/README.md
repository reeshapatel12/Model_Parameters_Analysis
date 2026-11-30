# JWS model data

The raw catalog and SBML extraction tables are coordinated by [`jws_models/jws_full_extraction.py`](../../jws_models/jws_full_extraction.py) and serialized by [`jws_export.py`](../../jws_models/jws_export.py). [`normalize_jws_values.py`](../../jws_models/normalize_jws_values.py) writes the normalized tables and modal-unit report. The workbook is [`jws_annotated_model_elements_full.xlsx`](jws_annotated_model_elements_full.xlsx); [`extraction_readme.json`](extraction_readme.json) and [`catalog_page_audit.json`](catalog_page_audit.json) record run and catalog-page details.

## CSV columns

### `parameters.csv`

- `Model`: JWS model identifier.
- `Scope`: whether a parameter is model-wide or reaction-scoped.
- `Reaction ID`: reaction identifier for a local kinetic parameter.
- `Parameter ID`: SBML parameter identifier.
- `Value`, `Units`: original numeric value and unit string.
- `Is directly RDF annotated`: whether the parameter has a direct annotation.
- `Qualifiers`: RDF qualifiers attached to the parameter.
- `Annotation IDs`: identifiers in the annotations.
- `SBML source URL`: source SBML link.

### `parameters_normalized.csv`

Contains every `parameters.csv` column plus `normalized_value` (value converted to a selected modal unit), `normalized_units` (target unit), and `conversion_status` (conversion result).

### `annotated_elements.csv`

- `No.`: row number in the export.
- `Model`: JWS model identifier.
- `Element type`: SBML element category, such as species, reaction, or compartment.
- `Element ID`: SBML identifier for the element.
- `Element name`: element display name, if present.
- `Compartment`: containing compartment, when applicable.
- `Qualifier`: RDF relationship type.
- `Annotation IDs`: annotation identifiers.
- `Annotation URLs`: links for those identifiers.
- `Numerical property`: kind of value recorded, such as initial amount or compartment size.
- `Numerical value`, `Unit`: original value and unit.
- `Kinetic rate law`: reaction rate expression, when present.
- `Rate-law parameters`: parameter identifiers referenced by the rate expression.
- `Reactants`, `Products`, `Modifiers`: reaction participants grouped by role.
- `SBO term`: Systems Biology Ontology term, when present.
- `Initial assignment`: SBML initial-assignment expression, when present.
- `Notes`: source notes or extraction context.
- `SBML source URL`, `Model page URL`: source file and model page links.

### `annotated_elements_normalized.csv`

Contains every `annotated_elements.csv` column plus `normalized_value`, `normalized_units`, and `conversion_status`, describing value conversion and its result.

### `annotation_links.csv`

- `Model`: JWS model identifier.
- `Element type`, `Element ID`: annotated SBML element.
- `Qualifier`: RDF relationship between the element and its annotation.
- `Database`: annotation namespace or target database.
- `Database ID`: identifier in that database.
- `Annotation URL`: link to the annotation target.
- `SBML source URL`: source model file link.

### `complete_element_inventory.csv`

- `Model`: JWS model identifier.
- `Element type`, `Element ID`, `Element name`: element category and identity.
- `Compartment`: containing compartment, if applicable.
- `Annotation IDs`, `Annotation URLs`: annotations found for the element.
- `Is directly annotated`: whether the element itself has an RDF annotation.
- `SBML source URL`: source model file link.

This table includes elements without direct annotations as well as annotated elements.

### `model_inventory.csv`

- `Model`: JWS model identifier.
- `Organism`, `Tissue`, `Process`: biological context from the catalog.
- `Model type`: type label supplied by JWS.
- `Download status`: result of obtaining/parsing the model.
- `Directly annotated elements`: count of directly annotated elements.
- `Annotated species`, `Total species`: annotated and total species counts.
- `Annotated reactions`, `Total reactions`: annotated and total reaction counts.
- `Total compartments`, `Annotated compartments`: total and annotated compartment counts.
- `Total parameters`: parameter count.
- `Direct RDF links`: number of direct RDF links.
- `SBML SHA256`: checksum of the source file.
- `Error`: download or extraction error, if any.
- `SBML source URL`, `Model page URL`: source and catalog links.

### `model_references.csv`

This uses the same model-reference columns described in [`detailed_curated/README.md`](../detailed_curated/README.md): `Model`, `Qualifier`, `Database`, `Database ID`, `URL`, and `SBML source URL`.

### `reaction_kinetics.csv`

This uses the same reaction-kinetics columns described in [`detailed_curated/README.md`](../detailed_curated/README.md): model/reaction identifiers and name, direct-annotation flag, reaction annotations, reactants/products/modifiers, kinetic formula, rate-law parameters, kinetic MathML, and source URL.

### `modal_units.csv`

- `dimensionality`: physical dimension of the values.
- `most_common_unit`: selected most frequent parseable unit for that dimension.
- `count`: number of observations supporting the selected unit.
