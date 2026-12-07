# Similar_models

## Purpose

Use this skill to assess whether cross-database model records describe the same
biological/computational model, rather than merely sharing a publication,
author, name token, or reaction participant. Produce a separate AI-attributed
decision CSV and a human-readable Markdown review; never overwrite the
human-maintained [`model_identity_decisions.csv`](../data/analysis/publication_overlap/model_identity_decisions.csv).

## When to Use

- Reviewing preprocessed cross-database model-pair evidence.
- Creating or refreshing AI-assisted identity decisions and model summaries.
- Applying the identity labels used by the publication-overlap workflow.

## Evidence and Method

Use the evidence already gathered for each pair in
[`model_identity_review.csv`](../data/analysis/publication_overlap/model_identity_review.csv),
including publication identifiers/titles/years, model names, contexts,
structure evidence, SBML hashes, reaction/kinetic similarity, and the matching
script's rationale. The candidate generation and evidence definitions are
implemented in
[`identify_cross_database_publication_matches.py`](../analysis/identify_cross_database_publication_matches.py).
The broader title-comparison approach is described in
[`comprehensive_cross_database_matching.py`](../analysis/comprehensive_cross_database_matching.py).

When raw text comparison is needed, follow the repository's use of
`difflib.SequenceMatcher(None, normalized_a, normalized_b, autojunk=False).ratio()`.
The Python [`difflib` documentation](https://docs.python.org/3.13/library/difflib.html)
and implementation describe a longest-contiguous-matching-subsequence approach:
`ratio()` is `2 * matched_characters / total_characters`. It is not edit
distance, a probability, or model identity. Keep the sequence order stable
(database A then database B), normalize both titles using the matching
script's NFKD/casefold/accent-and-punctuation removal, and retain the score
alongside the compared evidence. The comprehensive matcher treats ratios of
0.85 and above as strong, 0.70 and above as moderate, and 0.50 and above as
weak evidence for title similarity. Do not apply these title thresholds to
model identity by themselves.

Weight evidence in this order:

1. Direct model evidence: identical SBML hashes, when both hashes are present;
   reaction structure, kinetic formula, and parameter agreement; and specific
   model structure/context.
2. Publication evidence: shared DOI/PMID/PMCID or other identifiers, then
   exact/near title and year evidence. Publication identity associates models
   with a work; it does not establish that the models are identical.
3. Model-name and description evidence: useful for finding candidates, but
   weak in isolation. Shared authors, generic terms, organism, or reaction
   participants are not proof.

An unavailable hash is not a mismatch. Different hashes alone do not prove
different models. Missing or zero similarity scores must be interpreted with
the accompanying extraction/comparability status; do not treat missing data as
negative evidence. Contradictory strong evidence should lead to `uncertain`
unless it clearly supports one of the distinct-publication/model categories.

## Classification

Use exactly one of these values for every assessed pair:

- `same_model` — Confirmed identity supported by direct model evidence, such as
  identical SBML content, with no material contradictory evidence. Set
  `canonical_model_key` only when this conclusion is defensible.
- `probable_same_model` — Multiple independent strong signals agree (for
  example, exact publication evidence plus near-identical reaction, kinetic,
  and structure evidence), but direct confirmation is unavailable.
- `potentially_similar` — At least one credible connection exists, but evidence
  is weak or incomplete. This is appropriate for shared names, reactions, or
  publication evidence without sufficient identity evidence.
- `different_models_same_publication` — Strong evidence links both records to
  the same publication, while model-specific evidence clearly distinguishes
  them. Do not infer this only from distinct database IDs or different hashes.
- `different_publications` — Both records have reliable, explicitly
  incompatible publication evidence and no persuasive shared-publication
  evidence. Missing publication metadata is not evidence of different works.
- `uncertain` — Evidence is conflicting, sparse, or not comparable enough to
  support another label.
- `unreviewed` — The pair could not be assessed (for example, required pair
  identity fields are absent). Explain the limitation; do not use this as a
  default for a completed assessment.

Do not force a positive or negative identity conclusion. The current
publication-overlap dataset may legitimately contain no `same_model` rows if
direct confirmation is absent.

## Operational Rules for the Current Dataset

Use the following reproducible rules when applying this skill to
`model_identity_review.csv`; evidence exceptions take precedence over a simple
threshold:

- `same_model`: matching SBML hashes are reported as identical/equal/same.
- `probable_same_model`: the preprocessed assessment is already
  `probable_same_model`, publication evidence is shared, all three reaction,
  kinetic-formula, and parameter similarity scores are at least 85%, and the
  hash comparison is not `different`.
- `different_models_same_publication`: publication evidence is shared, the
  hashes differ, all three reaction/kinetic similarity scores are below 10%,
  and model-name similarity is below 50%.
- `different_publications`: both publication titles and years are present,
  the normalized-title SequenceMatcher score is below 50%, the years differ
  by at least three, and neither shared identifiers nor a description-title
  link suggests a shared work.
- `uncertain`: publication metadata conflicts with a description-title link,
  or shared-publication evidence coexists with differing SBML hashes without
  enough structural evidence to call distinct models.
- `potentially_similar`: the pair has a credible preprocessed candidate
  connection but meets none of the stronger rules above.
- `unreviewed`: one or more database/model identifiers needed to identify the
  pair are absent.

Do not treat a zero/missing similarity score as a mismatch unless the
preprocessed evidence establishes that the comparison was performed and is
meaningful. A differing hash alone never qualifies as
`different_models_same_publication`.

## Procedure

1. Read the current input and verify its headers and row count. The normal input
   is `data/analysis/publication_overlap/model_identity_review.csv`; it
   contains candidate pairs and evidence from all contributing preprocessed
   sources. Assess each input pair once. Do not enumerate unsupported
   cross-database pairs that are absent from this candidate file.
2. For each pair, compare the direct model evidence before publication,
   name, and description evidence. Use the actual precomputed similarity
   fields where present. If calculating a text ratio, normalize the text and
   use `SequenceMatcher` with `autojunk=False`; record that the ratio is a
   lead, not a probability.
3. Assign one classification from the list above. Write a concise, evidence-
   specific explanation in `review_notes`; distinguish facts from inference
   and call out missing or non-comparable data. Never copy a weak automatic
   label into a stronger category without supporting evidence.
4. Create a factual summary of each model record using its available name,
   database, publication, year, context, and structure evidence. Use two or
   three short sentences; state when key information is missing rather than
   inventing it. Reuse one summary per unique model key in the Markdown output.
5. Write `model_identity_decisions_<AI-name>_<version>.csv`, with exactly the
   same eight columns and order as
   `model_identity_decisions.csv`:
   `database_a, model_id_a, database_b, model_id_b, identity_decision,
   canonical_model_key, reviewer, review_notes`.
   Set `reviewer` to the AI name and version. If the runtime does not expose
   the underlying model version, say `version unavailable` in the reviewer
   value and filename; never guess. Keep `canonical_model_key` blank except
   for defensible `same_model` decisions.
6. Write `model_identity_decisions.md`. Include a summary for each unique
   model as a bulleted list. Then include every pair decision as a heading
   followed by bullets for all eight CSV fields, preserving field values, and
   link each pair to the two model-summary anchors where practical. The
   Markdown must agree exactly with the CSV; do not shorten values or omit
   decisions.
7. Keep both generated outputs separate from the human decision file. Update
   the folder README inventory and document the new input/output relationship.

## Validation

- The AI CSV header and order exactly match the human decision CSV.
- Every input pair appears exactly once; there are no duplicate pair keys or
  missing model IDs.
- Every decision belongs to the allowed classification list. A canonical key
  is present only for `same_model`.
- The reviewer and generated filename accurately identify the AI/version, or
  explicitly state that the version is unavailable.
- Every unique model has a two- or three-sentence summary grounded in its
  available evidence.
- The Markdown contains all CSV decisions and all eight decision fields for
  each pair. Confirm that summaries and decisions correspond to the same
  database/model IDs.
- Preserve the human-authored decisions unchanged and explain any validation
  failures rather than silently dropping rows.
