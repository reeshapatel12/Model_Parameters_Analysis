# JWS Models

## Purpose

This folder contains scripts for collecting, analyzing, and normalizing model data from JWS Online. The workflows discover models, download SBML, extract elements and annotations, optionally retrieve publication metadata, and normalize numerical values using the repository's shared unit-normalization utilities.

The scripts write generated data to [`../data/jws/`](../data/jws/) by default. Run the commands below from the repository root. Network-backed scripts retrieve public JWS catalog, manuscript, model-page, and SBML data.

## Running the workflows

```sh
python jws_models/jws_full_extraction.py
python jws_models/extract_online_metadata.py
python jws_models/normalize_jws_values.py
```

The full extraction script accepts `--out`, `--delay`, `--csv-only`, and `--max-models`; a limited `--max-models` run is marked incomplete. The online metadata script accepts `--base-url`, `--out`, `--delay`, `--max-models`, and `--workers`; a limited run is partial. Normalization expects the extracted parameter CSV to exist in `data/jws/`.

## Scripts and modules

### [`jws_full_extraction.py`](./jws_full_extraction.py)

Coordinates the full public-catalog harvest, including SBML caching, extraction, completeness reporting, and exports.

**Sources (inputs)**

- [JWS model catalog](https://jjj.mib.ac.uk/models/) — Paginated model list and catalog metadata.
- [JWS SBML download endpoint](https://jjj.mib.ac.uk/models/) — The script downloads each model's SBML from its `/models/{slug}/sbml/?download=1` endpoint.
- [`../data/jws/sbml_cache/`](../data/jws/sbml_cache/) — Reuses valid cached model XML when available; `--out` can select another output directory.
- [`jws_catalog.py`](./jws_catalog.py), [`jws_sbml.py`](./jws_sbml.py), [`jws_config.py`](./jws_config.py), and [`jws_export.py`](./jws_export.py) — Catalog discovery, SBML parsing, column definitions, and serialization helpers.

**Outputs**

- [`../data/jws/annotated_elements.csv`](../data/jws/annotated_elements.csv) — Directly RDF-annotated model elements and their numerical/context fields.
- [`../data/jws/annotation_links.csv`](../data/jws/annotation_links.csv) — Element-level annotation links.
- [`../data/jws/reaction_kinetics.csv`](../data/jws/reaction_kinetics.csv) — Reaction formulas and related participants and parameters.
- [`../data/jws/parameters.csv`](../data/jws/parameters.csv) — Global and local SBML parameters.
- [`../data/jws/model_references.csv`](../data/jws/model_references.csv) — Model-level RDF references found in SBML.
- [`../data/jws/model_inventory.csv`](../data/jws/model_inventory.csv) — Per-model metadata, counts, status, and source checksum.
- [`../data/jws/complete_element_inventory.csv`](../data/jws/complete_element_inventory.csv) — Species, reactions, and compartments, including elements without annotations.
- [`../data/jws/catalog_page_audit.json`](../data/jws/catalog_page_audit.json) and [`../data/jws/extraction_readme.json`](../data/jws/extraction_readme.json) — Catalog-page audit and extraction status/coverage summary.
- [`../data/jws/jws_annotated_model_elements_full.xlsx`](../data/jws/jws_annotated_model_elements_full.xlsx) — Formatted multi-sheet workbook, unless `--csv-only` is set or `openpyxl` is unavailable.
- [`../data/jws/sbml_cache/`](../data/jws/sbml_cache/) — The script caches successfully downloaded SBML as `<model-slug>.xml`.

### [`extract_online_metadata.py`](./extract_online_metadata.py)

Retrieves JWS manuscript metadata and SBML model-level RDF metadata. Model creation dates and creators are read from SBML annotations when present; manuscript authors are retained separately and are not treated as verified model uploaders.

**Sources (inputs)**

- [JWS REST model catalog](https://jjj.biochem.sun.ac.za/rest/models/?format=json) — Model identifiers, status, and links to manuscript records.
- [JWS model pages](https://jjj.biochem.sun.ac.za/models/) — Used to confirm whether a model page has a manuscript link when a linked manuscript request fails; per-model pages are under `/models/{model_id}/`.
- [JWS SBML downloads](https://jjj.biochem.sun.ac.za/models/) — Per-model SBML at `/models/{model_id}/sbml/?download=1`; supplies model-level RDF references, `dcterms:created`, and `dcterms:creator`.
- [`jws_sbml.py`](./jws_sbml.py), [`jws_config.py`](./jws_config.py), and [`jws_full_extraction.py`](./jws_full_extraction.py) — SBML reference parsing, exported field definitions, and shared extraction context.

**Outputs**

- [`../data/jws/online_model_metadata.csv`](../data/jws/online_model_metadata.csv) — Model status, creation-date provenance, creator and publication fields, fetch statuses, and errors.
- [`../data/jws/model_references.csv`](../data/jws/model_references.csv) — Model-level RDF references parsed from each downloaded SBML document.
- [`../data/jws/online_metadata_extraction_audit.json`](../data/jws/online_metadata_extraction_audit.json) — Run completeness, source coverage, counts, and extraction settings.

### [`normalize_jws_values.py`](./normalize_jws_values.py)

Normalizes JWS parameter and annotated-element numerical values to the modal unit selected for each physical dimension.

**Sources (inputs)**

- [`../data/jws/parameters.csv`](../data/jws/parameters.csv) — Required extracted parameter values and units used to select modal units and normalize parameters.
- [`../data/jws/annotated_elements.csv`](../data/jws/annotated_elements.csv) — Optional annotated-element values; normalized only when this file exists.
- [`../unit_normalization/common.py`](../unit_normalization/common.py) — Shared functions for choosing modal units, converting tables, and writing unit choices.

**Outputs**

- [`../data/jws/parameters_normalized.csv`](../data/jws/parameters_normalized.csv) — Parameters with values converted to the selected modal units.
- [`../data/jws/modal_units.csv`](../data/jws/modal_units.csv) — Selected modal unit for each dimension and its observation count.
- [`../data/jws/annotated_elements_normalized.csv`](../data/jws/annotated_elements_normalized.csv) — Normalized annotated-element values, written only when the optional input exists.

### [`jws_catalog.py`](./jws_catalog.py)

Parses every page of the public JWS catalog and returns model metadata, duplicate counts, and a per-page audit to its caller.

**Sources (inputs)**

- [JWS model catalog](https://jjj.mib.ac.uk/models/) — Paginated listing pages containing model links and biological context.
- [`jws_config.py`](./jws_config.py) — Catalog URL constant.

**Outputs**

- No files are written directly. The function returns catalog metadata, duplicate counts, and per-page audit records in memory to [`jws_full_extraction.py`](./jws_full_extraction.py).

### [`jws_sbml.py`](./jws_sbml.py)

Parses one SBML document into annotation, kinetics, parameter, model-reference, and complete element tables.

**Sources (inputs)**

- SBML XML bytes and catalog metadata passed by [`jws_full_extraction.py`](./jws_full_extraction.py) or [`extract_online_metadata.py`](./extract_online_metadata.py).
- [`jws_sbml_utils.py`](./jws_sbml_utils.py) — XML, MathML, RDF annotation, identifier, and unit helpers.
- [`jws_config.py`](./jws_config.py) — Catalog URL and annotation-related settings.

**Outputs**

- No files are written directly. The parser returns tables and counts in memory; the extraction workflows serialize the tables into the linked CSV and workbook outputs above.

### [`jws_sbml_utils.py`](./jws_sbml_utils.py)

Provides low-level functions for reading SBML XML structure, formatting MathML, interpreting RDF links and identifiers, and inferring species units.

**Sources (inputs)**

- SBML XML elements, MathML nodes, RDF URLs, and values supplied in memory by [`jws_sbml.py`](./jws_sbml.py) and [`extract_online_metadata.py`](./extract_online_metadata.py).
- [`jws_config.py`](./jws_config.py) — RDF resource attribute and qualifier namespaces.

**Outputs**

- No files are written directly. The module returns parsed or normalized values to its callers.

### [`jws_export.py`](./jws_export.py)

Serializes extracted tables to CSV and, when `openpyxl` is installed, creates a formatted workbook.

**Sources (inputs)**

- Extracted table rows and the extraction summary passed by [`jws_full_extraction.py`](./jws_full_extraction.py).
- [`jws_config.py`](./jws_config.py) — CSV and workbook column definitions.

**Outputs**

- [`../data/jws/annotated_elements.csv`](../data/jws/annotated_elements.csv)
- [`../data/jws/annotation_links.csv`](../data/jws/annotation_links.csv)
- [`../data/jws/reaction_kinetics.csv`](../data/jws/reaction_kinetics.csv)
- [`../data/jws/parameters.csv`](../data/jws/parameters.csv)
- [`../data/jws/model_references.csv`](../data/jws/model_references.csv)
- [`../data/jws/model_inventory.csv`](../data/jws/model_inventory.csv)
- [`../data/jws/complete_element_inventory.csv`](../data/jws/complete_element_inventory.csv)
- [`../data/jws/jws_annotated_model_elements_full.xlsx`](../data/jws/jws_annotated_model_elements_full.xlsx) — Formatted workbook, when `openpyxl` is available.

### [`jws_config.py`](./jws_config.py)

Defines shared catalog and annotation constants and the column headers used by the JWS exports.

**Sources (inputs)**

- No external files or network data; values are defined in this module.

**Outputs**

- No files are written. Constants are imported by [`jws_catalog.py`](./jws_catalog.py), [`jws_sbml.py`](./jws_sbml.py), [`jws_sbml_utils.py`](./jws_sbml_utils.py), [`jws_export.py`](./jws_export.py), and [`extract_online_metadata.py`](./extract_online_metadata.py).

## Complete file inventory

- [`README.md`](./README.md) — Explains the JWS workflows and inventories all files in this folder.
- [`extract_online_metadata.py`](./extract_online_metadata.py) — Retrieves publication and model-level metadata; details its sources and outputs above.
- [`jws_catalog.py`](./jws_catalog.py) — Discovers models from the paginated JWS catalog.
- [`jws_config.py`](./jws_config.py) — Defines shared constants and table columns.
- [`jws_export.py`](./jws_export.py) — Writes CSV tables and the optional formatted workbook.
- [`jws_full_extraction.py`](./jws_full_extraction.py) — Orchestrates the full catalog and SBML extraction.
- [`jws_sbml.py`](./jws_sbml.py) — Parses SBML into extraction tables.
- [`jws_sbml_utils.py`](./jws_sbml_utils.py) — Provides low-level SBML and annotation helpers.
- [`normalize_jws_values.py`](./normalize_jws_values.py) — Normalizes extracted JWS numerical values.
- [`__pycache__/jws_catalog.cpython-312.pyc`](./__pycache__/jws_catalog.cpython-312.pyc) — Generated Python 3.12 bytecode for `jws_catalog.py`.
- [`__pycache__/jws_config.cpython-312.pyc`](./__pycache__/jws_config.cpython-312.pyc) — Generated Python 3.12 bytecode for `jws_config.py`.
- [`__pycache__/jws_export.cpython-312.pyc`](./__pycache__/jws_export.cpython-312.pyc) — Generated Python 3.12 bytecode for `jws_export.py`.
- [`__pycache__/jws_full_extraction.cpython-312.pyc`](./__pycache__/jws_full_extraction.cpython-312.pyc) — Generated Python 3.12 bytecode for `jws_full_extraction.py`.
- [`__pycache__/jws_sbml.cpython-312.pyc`](./__pycache__/jws_sbml.cpython-312.pyc) — Generated Python 3.12 bytecode for `jws_sbml.py`.
- [`__pycache__/jws_sbml_utils.cpython-312.pyc`](./__pycache__/jws_sbml_utils.cpython-312.pyc) — Generated Python 3.12 bytecode for `jws_sbml_utils.py`.
