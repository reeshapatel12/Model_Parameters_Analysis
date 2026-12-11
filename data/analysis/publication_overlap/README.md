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
- [`model_identity_review.csv`](./model_identity_review.csv) — Preprocessed candidate-pair evidence, including publication metadata, model contexts/structure, hash comparisons, similarity scores, and the matching script's rationale; input to the [similar models skill](../../../skills/similar_models.SKILL.md).
- [`model_identity_decisions.csv`](./model_identity_decisions.csv) — Existing reviewer decisions; read as persistent input and updated with current candidate pairs on each run.

The matching script uses publication identifiers (including DOI, PMID, and PMCID), titles and years, CellML description citations, model names, reaction signatures, model structure, and comparable raw SBML hashes where available. Hashes are only compared for JWS and VCell.

For an AI-assisted review of every preprocessed candidate pair, follow [`skills/similar_models.SKILL.md`](../../../skills/similar_models.SKILL.md). It uses [`model_identity_review.csv`](./model_identity_review.csv) as its evidence input and writes a separate AI-attributed decision CSV and Markdown report; it does not change the human-maintained decisions. The current runtime identified the assistant as Copilot but did not expose its underlying model version, which is recorded as unavailable in the generated filenames and reviewer value.

## GitHub-readable samples for large input CSVs

These documented source CSVs are not rendered as tables in GitHub's file view. Each table below includes every source column and a representative row without shortened cell values; the linked CSV remains the complete input.

### [`model_metadata_by_model.csv`](../../level2/model_metadata_by_model.csv)

| database | model_id | model_year | model_date | model_year_basis | publication_year | publication_ids | publication_title | has_publication | author_list | author_source | has_author | model_level_annotation_terms | annotation_source | has_model_level_annotation | model_type | model_type_class | has_model_type_metadata | type_source | model_annotation_text | has_model_annotation_text | model_level_annotation_assessed | model_type_assessed | has_explicit_units | explicit_unit_count | units_assessed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| JWS | achcar1 |  |  |  | 2013 | PMID:23865459; PMCID:PMC4768353; DOI:10.1111/febs.12436 | Explicit consideration of topological and parameter uncertainty gives new insights into a well-established model of glycolysis. | True | Fiona Achcar; Michael P Barrett; Rainer Breitling | JWS linked manuscript authors; not model-uploader metadata | True |  | Direct model-level RDF annotations in downloaded JWS SBML | False | silicon cell | Other | True | data/jws/model_inventory.csv Model type |  |  | True |  |  |  |  |

### [`models_metadata.csv`](../../curated/raw/models_metadata.csv) — curated BioModels

| model_id | model_name | organism | authors | publication_id | publication_title | journal | publication_year | publication_url | description | cell_type | tissue | disease | pathway | modeling_approach | model_type | model_format | submission_id | submitter | tags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BIOMD0000001092 | Gautam2020-Metabolic network of Thermotoga sp. Strain RQ7 |  | Gautam J; Zhaohui Xu | BIOMD0000001092 | Construction and Validation of a Genome-Scale Metabolic Network of Thermotoga sp. Strain RQ7. | Applied biochemistry and biotechnology | 2021 |  | As in DOI: 10.1007/s12010-020-03470-z; Gautam2020_Metabolic network of Thermotoga sp. Strain RQ7; Gautam2020_FROG; Memote; Gautam2020_miniFROG |  |  |  |  | constraint-based model |  | SBML | MODEL2204110002 | Zhaohui Xu; Mikal Daou; Tanisha Malpani |  |

### [`models_metadata.csv`](../../physiome/raw/models_metadata.csv) — Physiome

| model_id | source_database | model_collection | curated | model_name | organism | authors | publication_id | publication_title | publication_year | publication_year_source | cell_type | tissue | disease | pathway | modeling_approach | model_type | model_format | workspace_id | revision_id | source_file | exposure_id | repository_url | encoded_by | description | citation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PMR:exposure:236 | Physiome Model Repository | cellml_exposure |  | Renal Na+/H+ antiporter (NHE3) model |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | 236 | https://models.physiomeproject.org/e/236/view |  |  |  |

### [`reaction_kinetics.csv`](../../detailed_curated/reaction_kinetics.csv) — curated BioModels

| Model | Reaction ID | Reaction name | Is directly RDF annotated | Reaction annotations | Reactants | Products | Modifiers | Kinetic formula | Rate-law parameters | Kinetic MathML | SBML source URL |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BIOMD0000001064 | R_R182 |  | False |  | M_PPI (1) | M_PI (2) |  |  |  |  | https://www.biomodels.org/model/download/BIOMD0000001064 |

### [`reaction_kinetics.csv`](../../jws/reaction_kinetics.csv) — JWS

| Model | Reaction ID | Reaction name | Is directly RDF annotated | Reaction annotations | Reactants | Products | Modifiers | Kinetic formula | Rate-law parameters | Kinetic MathML | SBML source URL |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| orth1 | R_EX_h_e | H+ exchange | False |  | M_h_e (1) |  |  |  |  |  | https://jjj.mib.ac.uk/models/orth1/sbml/?download=1 |

### [`reaction_kinetics.csv`](../../detailed_vcell/reaction_kinetics.csv) — VCell

| Model | Reaction ID | Reaction name | Is directly RDF annotated | Reaction annotations | Reactants | Products | Modifiers | Kinetic formula | Rate-law parameters | Kinetic MathML | SBML source URL |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 148700996 | Ca_Channel | Ca Channel | False |  | Ca_extracellula (1) | Ca_cytosol (1) | _2Dcorr_PM | J_Ca_Channel | J_Ca_Channel=? [Unit_umol_dm_l_1_s_1] | &lt;ns0:math xmlns:ns0="http://www.w3.org/1998/Math/MathML"&gt;          <br>            &lt;ns0:ci&gt; J_Ca_Channel &lt;/ns0:ci&gt;<br>          &lt;/ns0:math&gt;<br>                   | https://vcell-dev.cam.uchc.edu/api/v0/biomodel/148700996/biomodel.sbml |

## Outputs

- [`publication_match_pairs.csv`](./publication_match_pairs.csv) — Candidate model pairs with matching methods, evidence, identity assessment, context, and structure comparisons. Candidates require interpretation and review.
- [`publication_match_groups.csv`](./publication_match_groups.csv) — Groups formed from shared publication identifiers or exact title/year evidence.
- [`publication_overlap_summary.csv`](./publication_overlap_summary.csv) — Overall counts and definitions for records, candidate pairs, evidence types, and decisions.
- [`publication_matches_by_database_pair.csv`](./publication_matches_by_database_pair.csv) — Candidate counts by each database pair and matching evidence category.
- [`model_identity_decisions.csv`](./model_identity_decisions.csv) — Persistent editable review decisions. Use `same_model` only to confirm identity; publication overlap alone does not mean models are the same.
- [`model_identity_review.csv`](./model_identity_review.csv) — Candidate pairs combined with the current reviewer/automatic decision and notes.
- [`model_identity_groups.csv`](./model_identity_groups.csv) — Models grouped by confirmed or provisional identity, with canonical-record and unresolved-candidate status.
- [`model_identity_resolution_summary.csv`](./model_identity_resolution_summary.csv) — Counts and definitions summarizing identity decisions and groups.
- [`model_identity_decisions_Copilot_version_unavailable.csv`](./model_identity_decisions_Copilot_version_unavailable.csv) — AI-assisted identity decisions for the preprocessed candidate pairs, with the same eight columns as the human decision file. These assessments are not human-confirmed.
- [`model_identity_decisions.md`](./model_identity_decisions.md) — Human-readable AI review with summaries for each unique model and a bulleted record of every pair decision.

## GitHub-readable samples for large output CSVs

GitHub does not render these large output CSV files as tables in its file view. Each excerpt includes every output column and preserves the sampled values; use the linked CSVs above for the complete data.

### [`model_identity_decisions.csv`](./model_identity_decisions.csv)

| database_a | model_id_a | database_b | model_id_b | identity_decision | canonical_model_key | reviewer | review_notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| JWS | gorlich1 | VCDB (VCell) | 9590643 | potentially_similar |  | automatic | model names share token(s): gorlich; this is not proof of model identity. |

### [`model_identity_decisions_Copilot_version_unavailable.csv`](./model_identity_decisions_Copilot_version_unavailable.csv)

| database_a | model_id_a | database_b | model_id_b | identity_decision | canonical_model_key | reviewer | review_notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BMDB curated | BIOMD0000000010 | JWS | kholodenko2 | probable_same_model |  | Copilot (version unavailable) | Independent publication evidence and strong model evidence agree: reaction-structure similarity 100.0%, kinetic-formula similarity 100.0%, and reaction-parameter similarity 100.0%. SBML hashes are not comparable; this remains a probable, not confirmed, identity. |

### [`model_identity_groups.csv`](./model_identity_groups.csv)

| identity_group_id | identity_status | member_count | member_model_keys | member_models | confirmed_same_model_pairs | probable_same_model_pairs | open_candidate_pairs | potentially_similar_candidate_pairs | uncertain_candidate_pairs | reviewed_distinct_candidate_pairs | not_same_publication_candidate_pairs | canonical_selection_status | canonical_model_key | canonical_model_name | canonical_model_context | canonical_model_structure_evidence | canonical_database | canonical_model_id | canonical_model_year | canonical_model_date | canonical_model_year_basis | canonical_publication_year | canonical_publication_ids | canonical_publication_title | canonical_has_publication | canonical_author_list | canonical_author_source | canonical_has_author | canonical_model_level_annotation_terms | canonical_annotation_source | canonical_has_model_level_annotation | canonical_model_type | canonical_model_type_class | canonical_has_model_type_metadata | canonical_type_source | canonical_model_annotation_text | canonical_has_model_annotation_text | canonical_model_level_annotation_assessed | canonical_model_type_assessed | canonical_has_explicit_units | canonical_explicit_unit_count | canonical_units_assessed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MODEL-00160 | probable_same_model | 2 | BMDB curated::BIOMD0000000160; JWS::xie1 | BMDB curated::BIOMD0000000160 [Xie2007_CircClock]; JWS::xie1 [xie1] | 0 | 1 | 0 | 8 | 0 | 0 | 0 | pending |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

### [`model_identity_review.csv`](./model_identity_review.csv)

| database_a | model_id_a | model_name_a | publication_title_a | publication_title_source_a | publication_year_a | publication_year_source_a | publication_ids_a | publication_reference_text_a | reference_evidence_a | model_context_a | model_structure_evidence_a | sbml_sha256_a | database_b | model_id_b | model_name_b | publication_title_b | publication_title_source_b | publication_year_b | publication_year_source_b | publication_ids_b | publication_reference_text_b | reference_evidence_b | model_context_b | model_structure_evidence_b | sbml_sha256_b | sbml_sha256_comparison | reaction_structure_similarity_pct | kinetic_formula_similarity_pct | reaction_parameter_similarity_pct | automatic_identity_assessment | automatic_identity_rationale | match_methods | shared_identifiers | description_title_evidence | shared_model_name_tokens | shared_reaction_signature_count | publication_title_similarity_pct | model_name_similarity_pct | publication_evidence_strength | review_note | identity_decision | canonical_model_key | reviewer | review_notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CellML (Physiome) | PMR:exposure:137 | Library of metabolic components in CellML |  |  |  |  |  |  | https://models.physiomeproject.org/e/137/view |  |  |  | VCDB (VCell) | 84241317 | FRAP2_Two components |  |  |  |  |  |  |  |  | Download status=ok; Total species=2; Total reactions=0; Total compartments=3; Total parameters=14 | 99bf8da767a0e34af9b64066131785542704ad996a397116f8df94ef5a55e916 | not_comparable |  |  |  | potentially_similar | model names share token(s): components; this is not proof of model identity. | shared_model_name_token |  |  | components | 0 |  | 49.2 | weak_model_name_overlap | Shared model-name tokens are weak leads; verify biological context and publication evidence. | potentially_similar |  | automatic | model names share token(s): components; this is not proof of model identity. |

### [`publication_match_pairs.csv`](./publication_match_pairs.csv)

| database_a | model_id_a | model_name_a | publication_title_a | publication_title_source_a | publication_year_a | publication_year_source_a | publication_ids_a | publication_reference_text_a | reference_evidence_a | model_context_a | model_structure_evidence_a | sbml_sha256_a | database_b | model_id_b | model_name_b | publication_title_b | publication_title_source_b | publication_year_b | publication_year_source_b | publication_ids_b | publication_reference_text_b | reference_evidence_b | model_context_b | model_structure_evidence_b | sbml_sha256_b | sbml_sha256_comparison | reaction_structure_similarity_pct | kinetic_formula_similarity_pct | reaction_parameter_similarity_pct | automatic_identity_assessment | automatic_identity_rationale | match_methods | shared_identifiers | description_title_evidence | shared_model_name_tokens | shared_reaction_signature_count | publication_title_similarity_pct | model_name_similarity_pct | publication_evidence_strength | review_note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CellML (Physiome) | PMR:exposure:137 | Library of metabolic components in CellML |  |  |  |  |  |  | https://models.physiomeproject.org/e/137/view |  |  |  | VCDB (VCell) | 84241317 | FRAP2_Two components |  |  |  |  |  |  |  |  | Download status=ok; Total species=2; Total reactions=0; Total compartments=3; Total parameters=14 | 99bf8da767a0e34af9b64066131785542704ad996a397116f8df94ef5a55e916 | not_comparable |  |  |  | potentially_similar | model names share token(s): components; this is not proof of model identity. | shared_model_name_token |  |  | components | 0 |  | 49.2 | weak_model_name_overlap | Shared model-name tokens are weak leads; verify biological context and publication evidence. |

## Reviewing decisions

Edit `model_identity_decisions.csv` to review candidate pairs. Supported decisions are `unreviewed`, `potentially_similar`, `probable_same_model`, `same_model`, `different_models_same_publication`, `different_publications`, and `uncertain`. Set `canonical_model_key` only for `same_model`, using the format `<database>::<model_id>`. Manual decisions are retained on subsequent runs; generated reports are refreshed from the current input tables.

## Complete file inventory

- [`README.md`](./README.md) — Describes the analysis, its sources, outputs, and review workflow.
- [`model_identity_decisions.csv`](./model_identity_decisions.csv) — Persistent reviewer decisions consumed and updated by the matching script.
- [`model_identity_decisions_Copilot_version_unavailable.csv`](./model_identity_decisions_Copilot_version_unavailable.csv) — AI-attributed decisions for all preprocessed candidate pairs; separate from human review.
- [`model_identity_decisions.md`](./model_identity_decisions.md) — Pair-by-pair AI decision details and unique-model summaries.
- [`model_identity_groups.csv`](./model_identity_groups.csv) — Identity groups and canonical-selection status.
- [`model_identity_resolution_summary.csv`](./model_identity_resolution_summary.csv) — Identity-resolution summary metrics.
- [`model_identity_review.csv`](./model_identity_review.csv) — Candidate pair evidence with identity-review decisions.
- [`publication_match_groups.csv`](./publication_match_groups.csv) — Publication-evidence groups.
- [`publication_match_pairs.csv`](./publication_match_pairs.csv) — Pairwise publication/model match candidates.
- [`publication_matches_by_database_pair.csv`](./publication_matches_by_database_pair.csv) — Pair counts by database combination and evidence.
- [`publication_overlap_summary.csv`](./publication_overlap_summary.csv) — Overall publication-overlap summary metrics.
