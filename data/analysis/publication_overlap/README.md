# Publication overlap and model identity

## Purpose

This folder contains reports for cross-database model pairs linked by publication evidence or other model evidence. Candidate pairs are not all confirmed duplicates: publication overlap can connect distinct models, and weak name or reaction-signature evidence is intended for review rather than as an identity claim.

The producer is [`analysis/identify_cross_database_publication_matches.py`](../../../analysis/identify_cross_database_publication_matches.py). Run it from the repository root:

```sh
python analysis/identify_cross_database_publication_matches.py
```

By default, it writes its CSV reports here. `--output-dir` can select another directory. The script reuses the reviewer decisions in `model_identity_decisions.csv` when present, preserving manual decisions across runs.

## Sources (inputs)

- [`../../level2/model_metadata_by_model.csv`](../../level2/model_metadata_by_model.csv) — Cross-database model IDs, publication titles, years, and identifiers.
- [`../../curated/raw/models_metadata.csv`](../../curated/raw/models_metadata.csv), [`../../physiome/raw/models_metadata.csv`](../../physiome/raw/models_metadata.csv), [`../../jws/online_model_metadata.csv`](../../jws/online_model_metadata.csv), and [`../../vcell/raw/models_metadata.csv`](../../vcell/raw/models_metadata.csv) — Source model names, descriptions, publication/citation fields, identifiers, and biological context.
- [`../../jws/model_inventory.csv`](../../jws/model_inventory.csv) and [`../../detailed_vcell/model_inventory.csv`](../../detailed_vcell/model_inventory.csv) — Additional model counts, download status, and SBML checksums.
- [`../../detailed_curated/model_structure_counts.csv`](../../detailed_curated/model_structure_counts.csv), [`../../detailed_curated/model_inventory.csv`](../../detailed_curated/model_inventory.csv), [`../../detailed_cellml/cellml_model_audit.csv`](../../detailed_cellml/cellml_model_audit.csv), and [`../../detailed_vcell/model_inventory.csv`](../../detailed_vcell/model_inventory.csv) — Model structure and extraction-status evidence.
- [`../../detailed_curated/reaction_kinetics.csv`](../../detailed_curated/reaction_kinetics.csv), [`../../jws/reaction_kinetics.csv`](../../jws/reaction_kinetics.csv), and [`../../detailed_vcell/reaction_kinetics.csv`](../../detailed_vcell/reaction_kinetics.csv) — Reactants, products, modifiers, kinetic formulas, and rate-law parameters used for reaction-signature comparisons.
- [`model_identity_decisions.csv`](./model_identity_decisions.csv) — Existing reviewer decisions; read as persistent input and updated with current candidate pairs on each run.

The matching script uses publication identifiers (including DOI, PMID, and PMCID), titles and years, CellML description citations, model names, reaction signatures, model structure, and comparable raw SBML hashes where available. Hashes are only compared for JWS and VCell.

## GitHub-readable samples for large input CSVs

The following documented source CSVs exceed GitHub's table-preview limit and are not rendered as tables in its file view. These excerpts are provided for quick inspection only; use each linked source CSV for the complete input data.

### [`model_metadata_by_model.csv`](../../level2/model_metadata_by_model.csv)

| database | model_id | publication_year | publication_title | publication_ids |
|---|---|---:|---|---|
| JWS | achcar1 | 2013 | Explicit consideration of topological and parameter uncertainty gives new insights into a well-established… | PMID:23865459; PMCID:PMC4768353; DOI:10.1111/febs.12436 |

### [`models_metadata.csv`](../../curated/raw/models_metadata.csv) — curated BioModels

| model_id | model_name | publication_title | publication_year | authors |
|---|---|---|---:|---|
| BIOMD0000000001 | Edelstein1996 - EPSP ACh event | A kinetic mechanism for nicotinic acetylcholine receptors based on multiple allosteric transitions. | 1996 | S J Edelstein; O Schaad; E Henry; D Bertrand; J P Changeux |

### [`models_metadata.csv`](../../physiome/raw/models_metadata.csv) — Physiome

| model_id | model_name | publication_year | publication_year_source |
|---|---|---:|---|
| PMR:exposure:27d | An analysis of deformation-dependent electromechanical coupling in the mouse heart | 2012 | PMR exposure original-publication citation |

### [`reaction_kinetics.csv`](../../detailed_curated/reaction_kinetics.csv) — curated BioModels

| Model | Reaction ID | Reactants | Products | Kinetic formula |
|---|---|---|---|---|
| BIOMD0000000001 | React0 | B (1) | BL (1) | (comp1 * ((kf_0 * B) - (kr_0 * BL))) |

### [`reaction_kinetics.csv`](../../jws/reaction_kinetics.csv) — JWS

| Model | Reaction ID | Reactants | Products | Kinetic formula |
|---|---|---|---|---|
| abudukelimu1 | R10_drug_washout | drug (1); washout (1) | washout (1) | (compartment * k1 * drug * washout) |

### [`reaction_kinetics.csv`](../../detailed_vcell/reaction_kinetics.csv) — VCell

| Model | Reaction ID | Reactants | Products | Kinetic formula |
|---|---|---|---|---|
| 101962320 | r_PAforGa | Gactin (1) | Gactin_PA (1) | piecewise((Gactin * K_PA * laser) if ((Gactin gt 0) and (t gt t_start) and …) |

## Outputs

- [`publication_match_pairs.csv`](./publication_match_pairs.csv) — Candidate model pairs with matching methods, evidence, identity assessment, context, and structure comparisons. Candidates require interpretation and review.
- [`publication_match_groups.csv`](./publication_match_groups.csv) — Groups formed from shared publication identifiers or exact title/year evidence.
- [`publication_overlap_summary.csv`](./publication_overlap_summary.csv) — Overall counts and definitions for records, candidate pairs, evidence types, and decisions.
- [`publication_matches_by_database_pair.csv`](./publication_matches_by_database_pair.csv) — Candidate counts by each database pair and matching evidence category.
- [`model_identity_decisions.csv`](./model_identity_decisions.csv) — Persistent editable review decisions. Use `same_model` only to confirm identity; publication overlap alone does not mean models are the same.
- [`model_identity_review.csv`](./model_identity_review.csv) — Candidate pairs combined with the current reviewer/automatic decision and notes.
- [`model_identity_groups.csv`](./model_identity_groups.csv) — Models grouped by confirmed or provisional identity, with canonical-record and unresolved-candidate status.
- [`model_identity_resolution_summary.csv`](./model_identity_resolution_summary.csv) — Counts and definitions summarizing identity decisions and groups.

## GitHub-readable samples for large output CSVs

GitHub does not render these large output CSV files as tables in its file view. The following small excerpts show their structure; they are illustrative only. Use the linked CSVs above for the complete data.

### [`model_identity_decisions.csv`](./model_identity_decisions.csv)

| database_a | model_id_a | database_b | model_id_b | identity_decision |
|---|---|---|---|---|
| BMDB curated | BIOMD0000000001 | JWS | edelstein1 | potentially_similar |
| BMDB curated | BIOMD0000000002 | JWS | edelstein1 | potentially_similar |
| BMDB curated | BIOMD0000000003 | CellML (Physiome) | PMR:35a:…/goldbeter_1990_1.1.cellml | potentially_similar |

### [`model_identity_groups.csv`](./model_identity_groups.csv)

| identity_group_id | identity_status | member_count | canonical_selection_status |
|---|---|---:|---|
| MODEL-00001 | review_pending | 1 | single_record |
| MODEL-00002 | review_pending | 1 | single_record |
| MODEL-00003 | review_pending | 1 | single_record |

### [`model_identity_review.csv`](./model_identity_review.csv)

| database_a | model_id_a | database_b | model_id_b | identity_decision |
|---|---|---|---|---|
| BMDB curated | BIOMD0000000244 | JWS | abudukelimu1 | potentially_similar |
| BMDB curated | BIOMD0000000428 | JWS | achcar1 | potentially_similar |
| BMDB curated | BIOMD0000000428 | JWS | achcar10 | potentially_similar |

### [`publication_match_pairs.csv`](./publication_match_pairs.csv)

| database_a | model_id_a | database_b | model_id_b | publication_evidence_strength | automatic_identity_assessment |
|---|---|---|---|---|---|
| BMDB curated | BIOMD0000000244 | JWS | abudukelimu1 | reaction_signature_overlap | potentially_similar |
| BMDB curated | BIOMD0000000428 | JWS | achcar1 | weak_model_name_overlap | potentially_similar |
| BMDB curated | BIOMD0000000428 | JWS | achcar10 | weak_model_name_overlap | potentially_similar |

## Reviewing decisions

Edit `model_identity_decisions.csv` to review candidate pairs. Supported decisions are `unreviewed`, `potentially_similar`, `probable_same_model`, `same_model`, `different_models_same_publication`, `different_publications`, and `uncertain`. Set `canonical_model_key` only for `same_model`, using the format `<database>::<model_id>`. Manual decisions are retained on subsequent runs; generated reports are refreshed from the current input tables.

## Complete file inventory

- [`README.md`](./README.md) — Describes the analysis, its sources, outputs, and review workflow.
- [`model_identity_decisions.csv`](./model_identity_decisions.csv) — Persistent reviewer decisions consumed and updated by the matching script.
- [`model_identity_groups.csv`](./model_identity_groups.csv) — Identity groups and canonical-selection status.
- [`model_identity_resolution_summary.csv`](./model_identity_resolution_summary.csv) — Identity-resolution summary metrics.
- [`model_identity_review.csv`](./model_identity_review.csv) — Candidate pair evidence with identity-review decisions.
- [`publication_match_groups.csv`](./publication_match_groups.csv) — Publication-evidence groups.
- [`publication_match_pairs.csv`](./publication_match_pairs.csv) — Pairwise publication/model match candidates.
- [`publication_matches_by_database_pair.csv`](./publication_matches_by_database_pair.csv) — Pair counts by database combination and evidence.
- [`publication_overlap_summary.csv`](./publication_overlap_summary.csv) — Overall publication-overlap summary metrics.
