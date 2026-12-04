import csv
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from identify_cross_database_publication_matches import (
    add_description_title_matches,
    add_identifier_matches,
    add_model_name_token_matches,
    add_reaction_signature_matches,
    automatic_model_identity_assessment,
    build_identity_groups,
    extract_description_reference,
    extract_publication_identifiers,
    ensure_identity_decisions,
    make_identity_summary,
    make_database_pair_summary,
    multiset_jaccard_pct,
    normalize_title,
    normalize_year,
    publication_title_from_description_reference,
)


def model_record(database, model_id):
    return {
        "database": database,
        "model_id": model_id,
        "model_name": f"{database} {model_id}",
        "publication_title": "",
        "publication_year": "",
        "publication_ids": "",
        "model_context": "",
        "model_structure_evidence": "",
    }


def candidate(database_a, model_id_a, database_b, model_id_b, **extra):
    return {
        "database_a": database_a,
        "model_id_a": model_id_a,
        "database_b": database_b,
        "model_id_b": model_id_b,
        **extra,
    }


def automatic_evidence_record():
    return {
        "sbml_sha256": "",
        "model_structure_evidence": (
            "Total species=8; Total reactions=10; Total compartments=1; "
            "Total parameters=22"
        ),
        "reaction_signatures": {
            "structure": Counter(("A -> B", "B -> C")),
            "kinetic_formula": Counter(("k1*A", "k2*B")),
            "parameters": Counter(("k1", "k2")),
        },
    }


class IdentityReviewTests(unittest.TestCase):
    def test_multiset_similarity_counts_repeated_reactions_and_missing_data(self):
        self.assertEqual(
            multiset_jaccard_pct(Counter(("r1", "r1")), Counter(("r1", "r2"))),
            33.3,
        )
        self.assertEqual(multiset_jaccard_pct(Counter(), Counter()), "")

    def test_exact_publication_and_complete_structure_evidence_is_probable(self):
        record_a = automatic_evidence_record()
        record_b = automatic_evidence_record()

        assessment, rationale = automatic_model_identity_assessment(
            record_a,
            record_b,
            {"methods": {"exact_title_and_year"}},
        )

        self.assertEqual(assessment, "probable_same_model")
        self.assertIn("100% reaction participant", rationale)

    def test_automatic_assessment_requires_all_evidence(self):
        record_a = automatic_evidence_record()
        record_b = automatic_evidence_record()
        record_b["reaction_signatures"]["parameters"] = Counter(("k1", "k3"))

        assessment, rationale = automatic_model_identity_assessment(
            record_a,
            record_b,
            {"methods": {"exact_title_and_year"}},
        )

        self.assertEqual(assessment, "potentially_similar")
        self.assertIn("not proof", rationale)

        record_b = automatic_evidence_record()
        record_b["model_structure_evidence"] = (
            "Total species=9; Total reactions=10; Total compartments=1; "
            "Total parameters=22"
        )
        assessment, _ = automatic_model_identity_assessment(
            record_a,
            record_b,
            {"methods": {"exact_title_and_year"}},
        )
        self.assertEqual(assessment, "potentially_similar")

        record_b = automatic_evidence_record()
        assessment, _ = automatic_model_identity_assessment(
            record_a, record_b, {"methods": set()}
        )
        self.assertEqual(assessment, "")

    def test_description_citation_supplies_title_year_and_identifiers(self):
        description = (
            "Original paper reference is cited below: "
            "'Quantification of Short Term Signaling by the Epidermal Growth Factor "
            "Receptor', Boris N. Kholodenko, 1999. Journal of Biological Chemistry. "
            "DOI: 10.1000/example. PMID: 12345678"
        )
        reference = extract_description_reference(description)

        self.assertIn("Kholodenko", reference)
        self.assertEqual(
            publication_title_from_description_reference(reference),
            "Quantification of Short Term Signaling by the Epidermal Growth Factor Receptor",
        )
        self.assertEqual(normalize_year(reference), "1999")
        self.assertEqual(
            extract_publication_identifiers(description),
            {("DOI", "10.1000/example"), ("PMID", "12345678")},
        )
        self.assertEqual(
            publication_title_from_description_reference(
                "Reconstruction of the action potential of ventricular myocardial fibres, "
                "Beeler, G.W. and Reuter, H. 1977, Journal of Physiology"
            ),
            "Reconstruction of the action potential of ventricular myocardial fibres",
        )
        self.assertEqual(
            publication_title_from_description_reference(
                "Two compartment model of diazepam biotransformation in an organotypical "
                "culture of primary human hepatocytes, Ali Acikgoz et al, 2009, "
                "Toxicology and applied pharmacology"
            ),
            "Two compartment model of diazepam biotransformation in an organotypical "
            "culture of primary human hepatocytes",
        )

    def test_description_title_mention_adds_review_candidate(self):
        title = "A sufficiently long publication title about signaling"
        records = [
            {
                "database": "BMDB curated",
                "model_id": "b1",
                "publication_title": title,
                "normalized_title": normalize_title(title),
                "description_text": "",
            },
            {
                "database": "CellML (Physiome)",
                "model_id": "c1",
                "publication_title": "",
                "normalized_title": "",
                "description_text": normalize_title(
                    f"Model description cites {title}."
                ),
            },
        ]
        evidence = {}

        add_description_title_matches(records, evidence)

        pair_evidence = next(iter(evidence.values()))
        self.assertIn("description_title_mention", pair_evidence["methods"])
        self.assertIn(title, next(iter(pair_evidence["description_title_evidence"])))

    def test_description_identifiers_are_labeled_as_citation_evidence(self):
        identifier = ("PMID", "12345678")
        records = [
            {
                "database": "BMDB curated",
                "identifiers": {identifier},
                "description_identifiers": set(),
            },
            {
                "database": "CellML (Physiome)",
                "identifiers": {identifier},
                "description_identifiers": {identifier},
            },
        ]
        evidence = {}

        add_identifier_matches(records, evidence)

        methods = next(iter(evidence.values()))["methods"]
        self.assertIn("shared_identifier", methods)
        self.assertIn("description_reference_identifier", methods)

    def test_name_and_reaction_overlaps_are_flagged_as_weak_candidates(self):
        signature = (("a",), ("b",), ())
        records = [
            {
                "database": "BMDB curated",
                "model_id": "b1",
                "model_name": "Kholodenko1",
                "reaction_signatures": {"structure": Counter({signature: 1})},
            },
            {
                "database": "JWS",
                "model_id": "kholodenko2",
                "model_name": "Kholodenko2",
                "reaction_signatures": {"structure": Counter({signature: 1})},
            },
        ]
        evidence = {}

        add_model_name_token_matches(records, evidence)
        add_reaction_signature_matches(records, evidence)

        pair_evidence = next(iter(evidence.values()))
        self.assertIn("shared_model_name_token", pair_evidence["methods"])
        self.assertIn("shared_reaction_signature", pair_evidence["methods"])
        assessment, rationale = automatic_model_identity_assessment(
            automatic_evidence_record(),
            automatic_evidence_record(),
            pair_evidence,
        )
        self.assertEqual(assessment, "potentially_similar")
        self.assertIn("not proof", rationale)

    def test_potentially_similar_does_not_merge_identity_groups(self):
        records = [model_record("A", "a1"), model_record("B", "b1")]
        candidates = [
            candidate(
                "A",
                "a1",
                "B",
                "b1",
                automatic_identity_assessment="potentially_similar",
                automatic_identity_rationale="weak evidence",
            )
        ]
        with tempfile.TemporaryDirectory() as temporary_directory:
            decisions = ensure_identity_decisions(
                candidates, Path(temporary_directory) / "decisions.csv"
            )

        groups = build_identity_groups(records, candidates, decisions)

        self.assertEqual(decisions[0]["identity_decision"], "potentially_similar")
        self.assertEqual(decisions[0]["reviewer"], "automatic")
        self.assertEqual(len(groups), 2)
        self.assertTrue(
            all(
                group["potentially_similar_candidate_pairs"] == 1
                for group in groups
            )
        )

    def test_database_pair_summary_includes_all_six_pairs(self):
        rows = make_database_pair_summary([
            candidate(
                "BMDB curated",
                "b1",
                "CellML (Physiome)",
                "c1",
                match_methods="description_title_mention",
            )
        ])

        self.assertEqual(len(rows), 6)
        cellml_bmdb = next(
            row for row in rows
            if {row["database_a"], row["database_b"]}
            == {"BMDB curated", "CellML (Physiome)"}
        )
        self.assertEqual(cellml_bmdb["total_candidate_pairs"], 1)
        self.assertEqual(cellml_bmdb["description_title_mention_pairs"], 1)
        self.assertTrue(
            any(row["total_candidate_pairs"] == 0 for row in rows)
        )

    def test_automatic_match_forms_provisional_group_and_summary(self):
        records = [model_record("A", "a1"), model_record("B", "b1")]
        candidates = [
            candidate(
                "A",
                "a1",
                "B",
                "b1",
                automatic_identity_assessment="probable_same_model",
                automatic_identity_rationale="strong evidence",
            )
        ]
        with tempfile.TemporaryDirectory() as temporary_directory:
            decisions = ensure_identity_decisions(
                candidates, Path(temporary_directory) / "decisions.csv"
            )

        groups = build_identity_groups(records, candidates, decisions)
        summary = make_identity_summary(records, candidates, decisions, groups)
        metrics = {row["metric"]: row["value"] for row in summary}

        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["identity_status"], "probable_same_model")
        self.assertEqual(groups[0]["confirmed_same_model_pairs"], 0)
        self.assertEqual(groups[0]["probable_same_model_pairs"], 1)
        self.assertEqual(metrics["confirmed_duplicate_reductions"], 0)
        self.assertEqual(metrics["probable_duplicate_reductions"], 1)

    def test_stale_automatic_match_returns_to_unreviewed(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "decisions.csv"
            auto_candidate = candidate(
                "A",
                "a1",
                "B",
                "b1",
                automatic_identity_assessment="probable_same_model",
                automatic_identity_rationale="automatic evidence",
            )
            initial = ensure_identity_decisions([auto_candidate], path)
            self.assertEqual(initial[0]["identity_decision"], "probable_same_model")

            refreshed = ensure_identity_decisions(
                [candidate("A", "a1", "B", "b1")], path
            )

        self.assertEqual(refreshed[0]["identity_decision"], "unreviewed")
        self.assertEqual(refreshed[0]["reviewer"], "")

    def test_unreviewed_candidate_remains_two_pending_groups(self):
        records = [model_record("A", "a1"), model_record("B", "b1")]
        candidates = [candidate("A", "a1", "B", "b1")]
        decisions = [{
            **candidates[0],
            "identity_decision": "unreviewed",
            "canonical_model_key": "",
        }]

        groups = build_identity_groups(records, candidates, decisions)

        self.assertEqual(len(groups), 2)
        self.assertEqual({group["identity_status"] for group in groups}, {"review_pending"})

    def test_confirmed_pairs_merge_and_keep_explicit_canonical_record(self):
        records = [
            model_record("A", "a1"),
            model_record("B", "b1"),
            model_record("C", "c1"),
        ]
        candidates = [candidate("A", "a1", "B", "b1")]
        decisions = [{
            **candidates[0],
            "identity_decision": "same_model",
            "canonical_model_key": "B::b1",
        }]

        groups = build_identity_groups(records, candidates, decisions)
        merged = next(group for group in groups if group["member_count"] == 2)

        self.assertEqual(len(groups), 2)
        self.assertEqual(merged["identity_status"], "confirmed_same_model")
        self.assertEqual(merged["canonical_model_key"], "B::b1")
        self.assertEqual(merged["canonical_selection_status"], "selected")

    def test_confirmed_pair_without_canonical_selection_remains_one_group(self):
        records = [model_record("A", "a1"), model_record("B", "b1")]
        candidates = [candidate("A", "a1", "B", "b1")]
        decisions = [{
            **candidates[0],
            "identity_decision": "same_model",
            "canonical_model_key": "",
        }]

        groups = build_identity_groups(records, candidates, decisions)

        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["identity_status"], "confirmed_same_model")
        self.assertEqual(groups[0]["canonical_selection_status"], "pending")
        self.assertEqual(groups[0]["canonical_model_key"], "")

    def test_same_publication_decision_does_not_merge_distinct_models(self):
        records = [model_record("A", "a1"), model_record("B", "b1")]
        candidates = [candidate("A", "a1", "B", "b1")]
        decisions = [{
            **candidates[0],
            "identity_decision": "different_models_same_publication",
            "canonical_model_key": "",
        }]

        groups = build_identity_groups(records, candidates, decisions)

        self.assertEqual(len(groups), 2)
        self.assertEqual(
            {group["identity_status"] for group in groups},
            {"reviewed_nonduplicate"},
        )

    def test_false_publication_candidate_does_not_merge_models(self):
        records = [model_record("A", "a1"), model_record("B", "b1")]
        candidates = [candidate("A", "a1", "B", "b1")]
        decisions = [{
            **candidates[0],
            "identity_decision": "different_publications",
            "canonical_model_key": "",
        }]

        groups = build_identity_groups(records, candidates, decisions)

        self.assertEqual(len(groups), 2)
        self.assertEqual(
            {group["identity_status"] for group in groups},
            {"reviewed_nonduplicate"},
        )
        self.assertTrue(
            all(group["not_same_publication_candidate_pairs"] == 1 for group in groups)
        )

    def test_confirmed_identity_conflicts_with_different_models_decision(self):
        records = [
            model_record("A", "a1"),
            model_record("B", "b1"),
            model_record("C", "c1"),
        ]
        decisions = [
            {
                **candidate("A", "a1", "B", "b1"),
                "identity_decision": "same_model",
                "canonical_model_key": "",
            },
            {
                **candidate("B", "b1", "C", "c1"),
                "identity_decision": "same_model",
                "canonical_model_key": "",
            },
            {
                **candidate("A", "a1", "C", "c1"),
                "identity_decision": "different_models_same_publication",
                "canonical_model_key": "",
            },
        ]

        with self.assertRaisesRegex(ValueError, "Conflicting decisions"):
            build_identity_groups(records, [], decisions)

    def test_decision_file_preserves_reviews_and_appends_new_candidates(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "decisions.csv"
            with path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=[
                        "database_a",
                        "model_id_a",
                        "database_b",
                        "model_id_b",
                        "identity_decision",
                        "canonical_model_key",
                        "reviewer",
                        "review_notes",
                    ],
                )
                writer.writeheader()
                writer.writerow({
                    "database_a": "B",
                    "model_id_a": "b1",
                    "database_b": "A",
                    "model_id_b": "a1",
                    "identity_decision": "same_model",
                    "canonical_model_key": "A::a1",
                    "reviewer": "reviewer",
                    "review_notes": "same species and reactions",
                })

            rows = ensure_identity_decisions(
                [
                    candidate(
                        "A",
                        "a1",
                        "B",
                        "b1",
                        automatic_identity_assessment="probable_same_model",
                        automatic_identity_rationale="automatic evidence",
                    ),
                    candidate(
                        "A",
                        "a2",
                        "B",
                        "b2",
                        automatic_identity_assessment="probable_same_model",
                        automatic_identity_rationale="automatic evidence",
                    ),
                ],
                path,
            )

        self.assertEqual(len(rows), 2)
        reviewed = next(row for row in rows if row["model_id_a"] == "a1")
        new_candidate = next(row for row in rows if row["model_id_a"] == "a2")
        self.assertEqual(reviewed["identity_decision"], "same_model")
        self.assertEqual(reviewed["reviewer"], "reviewer")
        self.assertEqual(new_candidate["identity_decision"], "probable_same_model")
        self.assertEqual(new_candidate["reviewer"], "automatic")


if __name__ == "__main__":
    unittest.main()
