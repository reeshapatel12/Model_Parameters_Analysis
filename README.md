# Model Parameters Analysis
What statistical distributions characterize the numerical parameters used in published mechanistic models, and how do those distributions depend on parameter type and biological context?

## Script layout

Pipeline scripts are grouped by source: `curated_biomodels/`, `uncurated_biomodels/`, `cellml_models/` (Physiome), and `vcell_models/`. Curated BioModels species scripts are in `curated_biomodels/species/`; model annotation scripts are in `curated_biomodels/annotations/`. Run commands from the project root as shown below.

## Folder guides

- [`data/README.md`](data/README.md) — Navigates the extracted datasets, reports, and figures under `data/`.
- [`data/analysis/README.md`](data/analysis/README.md) — Describes cross-database analysis outputs and their producers.
- [`data/analysis/publication_overlap/README.md`](data/analysis/publication_overlap/README.md) — Explains publication-match candidates, identity-review decisions, and the generated reports.

## JWS Online annotated elements

`jws_models/jws_full_extraction.py` coordinates the JWS harvest. Catalog paging is in `jws_models/jws_catalog.py`, SBML table extraction is in `jws_models/jws_sbml.py`, low-level XML and annotation helpers are in `jws_models/jws_sbml_utils.py`, workbook columns and repository constants are in `jws_models/jws_config.py`, and CSV/XLSX writing is in `jws_models/jws_export.py`. Together they enumerate every page of the public JWS `/models/` catalog, download each listed model's SBML, and extract directly RDF-annotated model elements plus related links, reaction kinetics, parameters, model references, and inventory. The output workbook `data/jws/jws_annotated_model_elements_full.xlsx` follows the supplied workbook's sheet names, column order, and header styling. CSV tables and a per-page catalog audit are also written. The SBML files are cached under `data/jws/sbml_cache/` so later runs can reuse successful downloads. A complete run does not apply a model limit.

```sh
python jws_models/jws_full_extraction.py
```

## Extraction and unit statistics

`curated_biomodels/extract_params.py` extracts only curated BioModels records (`BIOMD…` identifiers) and marks each row with `curated=true`. It records model time units, compartment sizes, and species initial amounts/concentrations as distinct `record_type` values, alongside global and kinetic parameters. Curated pipeline files are isolated under `data/curated/`: raw tables in `raw/`, reports in `statistics/`, normalized parameters in `processed/`, and unit defaults in `config/`.

The extractor processes the full curated set:

```sh
python curated_biomodels/extract_params.py
```

## Curated BioModels ontology annotations

`curated_biomodels/annotations/extract_curated_biomodel_annotations.py` creates a model-level table for curated `BIOMD…` records only. It reads the model-level SBML annotations and writes the available GO, taxonomy, and MAMO identifiers (including `GO:0007173`, `10116`, or `MAMO_0000046` when present) to `data/curated/annotations/curated_biomodel_annotations.csv`. Multiple identifiers in a category are separated by semicolons; an empty field means no identifier was found for that category. Annotation extraction and summary outputs are kept under `data/curated/annotations/`.

Run `curated_biomodels/annotations/analyze_curated_biomodel_annotations.py` after extraction to count each observed identifier by category and include a `no term` count for each category. It writes `data/curated/annotations/curated_biomodel_annotation_statistics.csv`.

## Curated BioModels species

`curated_biomodels/species/extract_curated_species.py` creates a species-level table from curated `BIOMD…` models only at `data/curated/annotations/species_raw.csv`. It includes model and species identifiers, organism, text from each species `<notes>` block, species annotations (semicolon-separated when multiple identifiers exist), the SBML initial amount or concentration, and units. `curated_biomodels/species/analyze_curated_species_annotations.py` counts each annotation identifier by namespace and adds a `no data` count for species with no identifier in that namespace; it writes `data/curated/annotations/species_annotation_statistics.csv`. `curated_biomodels/species/process_curated_species.py` includes only species whose units have the dimensionality of moles and converts their values to `mole`; species with other, missing, or unparseable units are excluded. Output is `data/curated/annotations/species_processed.csv`. `curated_biomodels/species/analyze_curated_taxonomy_uniprot_values.py` writes the value distribution for the most frequent taxonomy–UniProt combination.

```sh
python curated_biomodels/species/extract_curated_species.py
python curated_biomodels/species/analyze_curated_species_annotations.py
python curated_biomodels/species/process_curated_species.py
python curated_biomodels/species/analyze_curated_taxonomy_uniprot_values.py
```

```sh
python curated_biomodels/annotations/extract_curated_biomodel_annotations.py
python curated_biomodels/annotations/analyze_curated_biomodel_annotations.py
```

## Detailed curated BioModels extraction

The separate modules under `curated_biomodels/detailed/` create a detailed curated BioModels workbook with the same seven-sheet layout and annotation fields as the JWS workbook. The extractor uses only curated `BIOMD…` identifiers, scans nested OMEX archives, and supports both SBML and direct CellML variable annotations. It writes the workbook, CSV tables, model audit, and OMEX cache under `data/detailed_curated/`.

```sh
python curated_biomodels/detailed/extract_detailed_curated.py
```

Run `python curated_biomodels/analyze_units.py` after extraction to generate `data/curated/statistics/unit_frequency.csv` and `unit_summary.json`. Frequencies are grouped by record type, and `data/curated/config/default_units.json` contains the most common parseable unit for each dimension.

The analysis also refreshes `data/curated/statistics/failed_models.csv`. A model is marked `non_normalizable_units` when a declared unit cannot be parsed, when a time unit is not a time dimension, when a compartment size unit is not a spatial dimension (including dimensionless or unresolved `volume`), or when a species unit is not a substance, mass, or dimensionless unit. The raw unit values and unit-frequency counts are retained for review; only role-compatible, parseable units contribute to default-unit selection.

Each parameter row includes the selected model context needed for analysis: `model_id`, `model_name`, organism, authors, publication ID and title, cell type, tissue, disease, pathway, modeling approach, model type, and format. Rows share the stable `model_id` key; `data/curated/raw/models_metadata.csv` stores the broader set of identifiable named metadata fields, including journal, year, description, and submitter. It does not store the full API JSON response.

## Level 1 database overview

The Level 1 workflow summarizes database inventories before comparing individual model elements. Run these steps from the repository root:

```sh
python level1_database_overview/fetch_biomodels_catalog.py
python level1_database_overview/extract_bmdb_created_dates.py
python level1_database_overview/summarize_years.py
python level1_database_overview/summarize_counts.py
```

The catalog step records BioModels curated, uncurated, and automatically generated records with site submission/modification dates. The creation-date step discovers the current BioModels SBML release archive, streams it once, and extracts curated-model `dcterms:created` values. It also retains each model's site submission date as a separate field so XML creation metadata is not confused with when BioModels first received the model. The summary scripts can run on saved inputs without making network requests.

Outputs are written under `data/level1/`. `database_counts.csv` reports available model, author, annotation, and explicit-unit counts/percentages plus latest-date fields with their date basis. VCell summaries use the detailed extraction in `data/detailed_vcell/`; annotation and unit metrics include assessed-model counts and coverage so SBML download failures are not treated as negative results. VCell `savedDate` is converted to a UTC saved-date proxy, not asserted to be the original creation date. `year_distributions.csv` retains BioModels `dcterms:created` and site submission dates as separate bases; curated BioModels model-year plots use `dcterms:created` only and leave missing dates undated. The file also includes VCell saved-date years. Blank values mean the repository does not currently have the required metadata or element extraction for that measure; they should not be read as zero. Unit placeholders such as “not explicitly declared” do not count as declared units. JWS and CellML upload/creation dates are not inferred where the current inventories do not provide them.

## Level 2 model metadata

After refreshing the source inventories and Level 1 date tables, run:

```sh
python cellml_models/enrich_physiome_metadata.py
python level1_database_overview/summarize_years.py
python level1_database_overview/summarize_counts.py
python level2_model_metadata/summarize_metadata.py
```

The Level 2 script writes `data/level2/model_metadata_by_model.csv`, `metadata_coverage.csv`, `model_level_annotations_by_year.csv`, and `vcell_statistics_by_year.csv`. Coverage separates model saved/creation dates from publication years and reports publication, model-level annotation, author, and type coverage. VCell ODE/PDE types are derived from successfully extracted SBML: Spatial diffusion/advection coefficients indicate PDE, while reaction/rate-rule models without those coefficients indicate ODE. Models without SBML are unassessed. VCell `savedDate` is a saved-date proxy, not a confirmed original creation date; linked publication authors are not verified model creators. The annual VCell statistics include model and publication counts, authors, annotation text and direct RDF annotations, explicit units, and ODE/PDE counts, with assessed denominators and coverage. Other databases use their source-specific type labels; missing classifications are not inferred. Author sources are source-specific, including BioModels `bibo:authorList`, rather than treating submitters as authors. CellML `dc:creator` values come from the model's source XML and can represent cited publication authors rather than repository submitters. CellML model annotations are joined by source file (not only by exposure/workspace) to avoid assigning one file's annotation to sibling models. Percentages include both total-inventory and assessed denominators where annotation audits cover only part of an inventory. If a source inventory does not expose a field, its count and percentages are blank and `models_assessed` is zero rather than treating unavailable data as a measured zero.

## Cross-database publication overlap

To find model records in CellML, JWS, curated BioModels, and VCell that may refer to the same publication, run:

```sh
python analysis/identify_cross_database_publication_matches.py
```

The script writes candidate matches and an editable identity-review workflow under `data/analysis/publication_overlap/`. It searches structured DOI, PMID, and PMCID fields plus CellML model descriptions, including labeled reference blocks; description-derived citations retain an excerpt and their title/year source in the pair report. It also checks exact title/year matches, exact publication titles mentioned in descriptions, near-title candidates (at least 80% string similarity, including year conflicts), infrequent model-name token overlaps (tokens appearing in no more than 50 records), shared normalized reaction-participant signatures, and identical raw SBML hashes. The name-token and reaction-signature methods intentionally produce weak leads for manual review, not identity claims. Reports include model names/IDs, publication evidence, biological context, and available species/reaction/compartment/parameter counts. Where data is available, they compare exact SBML SHA256 values and Jaccard overlap for normalized reaction participants, kinetic formulas, and rate-law parameters. Hash comparisons are only made for JWS and VCell, whose stored hashes cover raw SBML; the curated BioModels hash covers an OMEX archive and is not comparable. An identical SBML hash is strong byte-level evidence; a different or unavailable hash does not establish that models differ. The database-pair summary lists all six database combinations, including combinations with no candidates.

The script marks candidates `potentially_similar` for review. It assigns `probable_same_model` only when raw SBML SHA256 values match, or when a publication identifier/title-year match is accompanied by 100% reaction-participant, kinetic-formula, and parameter overlap plus equal species/reaction/compartment/parameter counts. These are provisional matches for manual review, not reviewer-confirmed duplicates; weak candidates are never merged into identity groups.

Review candidate pairs in `model_identity_decisions.csv` using one of these values in `identity_decision`:

- `same_model`: confirm that the records represent the same underlying model; these links are merged into one identity group.
- `probable_same_model`: assigned automatically by the evidence rule above; review it and replace it with a manual decision. It provisionally links the records but is reported separately from confirmed duplicates.
- `potentially_similar`: an automatically generated weak or incomplete evidence lead; it remains separate and is not merged.
- `different_models_same_publication`: confirm publication overlap but keep the models separate.
- `different_publications`: reject the publication match; keep the records separate.
- `uncertain`: leave the pair separate and mark it unresolved.
- `unreviewed`: leave the pair separate while it awaits review.

For a manually confirmed group, optionally set `canonical_model_key` to one member using `database::model_id` (for example, `JWS::achcar1`). If a group has multiple confirmed links, their non-empty canonical selections must agree. Without a selection, the group is still counted once, but its canonical source record remains pending. Probable groups do not receive a canonical selection until manually confirmed. Reviewer names and notes are preserved. Rerunning the script adds new candidate rows and refreshes only automatic `potentially_similar` and `probable_same_model` decisions; manual decisions are not overwritten. The source inventories are not changed.

`publication_match_pairs.csv` and `publication_match_groups.csv` show publication-overlap evidence; their pair/group counts are not counts of unique papers or confirmed duplicate models. `model_identity_review.csv` combines the candidate evidence with current decisions. `model_identity_groups.csv` contains one row per identity group: reviewer-confirmed links are marked `confirmed_same_model`, automatic links are marked `probable_same_model`, and unresolved candidates remain separate and explicitly marked. It carries the selected canonical record's Level 2 metadata in `canonical_*` columns; those columns remain blank for a group until a canonical record is selected after manual confirmation. `model_identity_resolution_summary.csv` reports confirmed and provisional duplicate reductions separately, as well as pending decisions. `model_identity_decisions.csv` is the persistent review input. The comparison uses `data/level2/model_metadata_by_model.csv`, augmented by source inventories; curated BioModels are included, while uncurated and autogenerated records are excluded. Missing publication metadata is not evidence that no publication or duplicate exists.

## Annual model and annotation graphics

After generating the Level 1 and Level 2 summaries, run:

```sh
python analysis/plot_model_year_trends.py
```

This writes three PNGs to `data/figures/`: annual model counts by database (plus a total), model-level annotation percentages by year (per assessed database and combined), and annual annotation counts split into paired annotated/unannotated bars and stacked by database. Dark shades indicate annotated models; light shades indicate no model-level annotation. To generate the same figures without JWS, run:

```sh
python analysis/plot_model_year_trends_without_jws.py
```

The second script writes separate files with `_without_jws` in their names, so both versions remain available. Matplotlib is required. BioModels curated model years use SBML `dcterms:created` only; records without that date are left undated, and site submission dates are not substituted. BioModels uncurated/autogenerated records are excluded from model-year counts because this SBML creation-date extraction covers curated models only. The JWS-inclusive plots use linked-publication year because no model upload/creation year was found; they label that basis and the combined totals mix date bases. JWS annotation rates include models with a linked-publication year; the extracted JWS SBML contains no direct model-level annotations, so its percentage is 0% for those publication years. BMDB uncurated/autogenerated models are not counted as unannotated because their annual annotation results are unavailable. CellML source-view dates are revision-file dates, not confirmed model upload dates.

The stacked Figure F2A and F2B alternatives are also in `analysis/level1_figures.ipynb`. F2A removes JWS from the model-year plot; curated BioModels uses SBML `dcterms:created`, not site submission date. F2B uses publication years. For VCell models linked to multiple publications, F2B assigns each model to its earliest linked publication year. CellML publication years prefer source XML `bqs:JournalArticle/dcterms:issued`; where absent, they use the year in the explicitly labeled PMR exposure “Original publication” citation. Missing years are reported in the F2B caption.

Every plot-generation script should put source provenance directly in its figure captions: input files, exact source fields or API endpoints for each series, date conversions, annotation numerator/denominator, filters, and limits on totals or coverage. Keep the details specific to the plotted data, rather than relying on this README alone.

Use [`database_color()` in `global_properties.py`](global_properties.py) for all database-specific colors in plots. Add new database aliases there so each database keeps the same color across visualizations.

## Uncurated and automatically generated BioModels

The separate scripts in `uncurated_biomodels/` apply the same extraction, unit review, and normalized-output steps to BioModels' uncurated submissions (`MODEL…`) and Path2Models autogenerated records (`BMID…` or records tagged as autogenerated). They write only under `data/uncurated/`, keeping this dataset separate from the curated pipeline while using the same `model_id` and parameter-column conventions.

Run the steps in order:

```sh
python uncurated_biomodels/extract_uncurated_params.py
python uncurated_biomodels/analyze_uncurated_units.py
python uncurated_biomodels/normalize_uncurated_params.py
```

## VCell models

The separate VCell pipeline selects public models referenced by publication records with data, educational models, and models owned by `CMC`, `CompCell`, or `ModelBrick`. It downloads each model's SBML and extracts the same time, compartment, species, global parameter, and kinetic parameter records as the BioModels pipelines. A model selected through more than one collection is extracted once; `model_collection` records all matching sources. `curated` is left blank because VCell does not provide the BioModels curation flag.

Run the steps in order:

```sh
python vcell_models/extract_vcell_params.py
python vcell_models/analyze_vcell_units.py
python vcell_models/normalize_vcell_params.py
```

VCell outputs are isolated under `data/vcell/`: raw parameter and model metadata tables, unit statistics and failed model records under `statistics/`, defaults under `config/`, and normalized parameters under `processed/`. The parameter table contains publication context when the publication endpoint links that model to a publication; broader identifiable fields are kept in `models_metadata.csv`. The extractor detects repeated API pages to avoid looping if the endpoint ignores its `startRow` pagination parameter.

For detailed SBML annotations, reaction kinetics, model references, parameter details, complete element inventories, linked publications, and per-model audit records, run:

```sh
python vcell_models/detailed/extract_vcell_detailed.py
```

This writes the detailed workbook and matching CSV/JSON files under `data/detailed_vcell/`. It uses the same five VCell sources as the parameter extractor, deduplicates models selected through multiple sources, and records models that could not be downloaded or parsed. See [`data/detailed_vcell/README.md`](data/detailed_vcell/README.md) for table descriptions and options.

## Physiome Model Repository

The separate Physiome pipeline reads the repository's processed model exposure list, FieldML collection, and musculoskeletal scaffold collection. It parses variables, initial values, and unit definitions from CellML files in each linked workspace archive. CellML does not use SBML's compartment and species elements, so records use `cellml_variable` and `time_unit` types. Entries without CellML files remain in the model metadata table and are recorded as unavailable for this CellML parameter extraction.

Run the steps in order:

```sh
python cellml_models/extract_physiome_params.py
python cellml_models/analyze_physiome_units.py
python cellml_models/normalize_physiome_params.py
```

Outputs are isolated under `data/physiome/`. The extractor resumes model IDs already saved in `models_metadata.csv`; use `python cellml_models/extract_physiome_params.py --restart` to replace the previous extraction.

Run `python cellml_models/enrich_physiome_metadata.py` after extracting the CellML inventory. It reads author metadata (`dc:creator`) and publication dates (`bqs:JournalArticle/dcterms:issued`) from each CellML source file, plus the per-file date shown in PMR's workspace source view, writing `data/physiome/raw/cellml_source_metadata.csv`. The extraction in `extract_physiome_params.py` also reads the year from an explicitly labeled PMR exposure “Original publication” citation when available. These are publication dates, not model creation dates. PMR's Source View/Semantic Metadata expose structured issued dates; Documentation or exposure text may show a citation year, while the Model Metadata tab may omit its year. The source-view file date is the file's date in that workspace revision; it is a dated-source proxy, not a guaranteed original upload date. The Level 1 and Level 2 summary scripts include the dates and authors after these steps.
