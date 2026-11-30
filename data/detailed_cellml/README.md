# Detailed CellML extraction

This folder contains a file-level extraction of CellML annotations, model components/variables, and resolvable initial values. The CSV extraction tables are produced by [`cellml_models/detailed/extract_all_cellml_annotations.py`](../../cellml_models/detailed/extract_all_cellml_annotations.py) through [`cellml_detail_export.py`](../../cellml_models/detailed/cellml_detail_export.py). Value-normalized tables are written by [`cellml_models/normalize_physiome_params.py`](../../cellml_models/normalize_physiome_params.py). The Excel workbook, [`cellml_annotated_models_with_values_units_full.xlsx`](cellml_annotated_models_with_values_units_full.xlsx), contains the detailed annotations and values.

## CSV columns

### `cellml_annotations_values.csv`

- `CellML model`: model name or source-file label.
- `Annotated model element`: name/identifier of the model, component, or variable carrying the annotation.
- `Element type`: kind of annotated CellML element.
- `Database`: annotation target database/namespace.
- `Database ID`: identifier in that database.
- `Annotation link`: URL for the annotation target.
- `Annotation relation`: RDF relation/qualifier connecting the element to the target.
- `Numerical value`: initial value resolved for the element, when available.
- `CellML units`: original CellML unit name for the value.
- `Value status`: how the value was obtained or why it is unavailable.
- `Biological interpretation`: interpretation associated with the annotated element, when available.
- `Value resolution / caution`: qualifications about how the numerical value was resolved.
- `Annotation source`: link or source location for the annotation.
- `Numerical value evidence`: source evidence supporting the value.

### `cellml_annotations_values_normalized.csv`

Contains every column in `cellml_annotations_values.csv`, followed by:

- `normalized_value`: value converted to the chosen modal unit for its dimension.
- `normalized_units`: selected target unit.
- `conversion_status`: whether conversion succeeded or why it did not.

### `cellml_element_inventory.csv`

- `Model ID`: repository identifier for the CellML model.
- `CellML model`: model name or source-file label.
- `Element type`: model, component, or variable.
- `Element ID`: CellML identifier for the element.
- `Element name`: human-readable element name, if present.
- `Component`: containing component for a variable.
- `CellML units`: unit name declared for the element.
- `Initial value`: value from the CellML variable's `initial_value`, if declared.
- `Annotation IDs`: identifiers attached directly to the element.
- `Annotation relations`: RDF qualifiers attached to those identifiers.
- `Is directly annotated`: whether the source element itself has annotation metadata.
- `Source file`: CellML file from which the element was extracted.

### `cellml_model_audit.csv`

- `Model ID`: repository identifier for the model.
- `CellML model`: model name or source-file label.
- `Workspace`: PMR workspace identifier.
- `Revision`: PMR revision identifier used for extraction.
- `Source file`: CellML file processed.
- `Exposure IDs`: PMR exposure records associated with the file.
- `Status`: extraction outcome for the file.
- `Total components`, `Annotated components`: number of components, and number identified as annotated, in the audit.
- `Total variables`, `Annotated variables`: number of variables, and number identified as annotated, in the audit.
- `Annotated elements`: total annotated model/component/variable elements found.
- `Annotation links`: number of annotation associations extracted.
- `Quantified elements`: number of elements with a resolvable value.
- `Error`: extraction error text, if any.

### `cellml_quantified_elements.csv`

- `CellML model`: model name or source-file label.
- `Element`: CellML variable identifier/name.
- `Numerical value`: resolved initial value.
- `CellML units`: original unit name.
- `Value provenance`: whether the value was direct, mapped across a connection, or calculated at time zero.
- `Notes`: context or qualifications for the value.
- `Value evidence`: source expression or evidence used to resolve it.

### `cellml_quantified_elements_normalized.csv`

Contains every column in `cellml_quantified_elements.csv`, followed by `normalized_value` (converted numeric value), `normalized_units` (target unit), and `conversion_status` (conversion result).

CellML source-file dates elsewhere in the data tree are PMR workspace revision file dates; they are not guaranteed to be original upload dates.
