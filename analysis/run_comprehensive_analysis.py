"""
Main script to run comprehensive cross-database model matching analysis.

This script performs a thorough analysis of models across all available
databases (BioModels, CellML, JWS, VCell) looking for:
- Exact identifier matches
- Publication title/year matches
- Structure similarity
- Citation connections
- Database conversion/export indicators
"""

import sys
import csv
from pathlib import Path
from collections import Counter

from comprehensive_cross_database_matching import CrossDatabaseAnalyzer


def print_summary_statistics(matches):
    """Print summary statistics about matches found."""
    if not matches:
        print("No matches found.")
        return

    print("\n" + "=" * 80)
    print("MATCHING SUMMARY STATISTICS")
    print("=" * 80)

    # Category breakdown
    categories = Counter(m["similarity_category"] for m in matches)
    print(f"\nTotal potential matches found: {len(matches)}")
    print("\nMatches by category:")
    for category, count in sorted(categories.items(), key=lambda x: -x[1]):
        percentage = round(100 * count / len(matches), 1)
        print(f"  {category}: {count} ({percentage}%)")

    # Database pairs
    db_pairs = Counter()
    for match in matches:
        pair = tuple(sorted([match["database_a"], match["database_b"]]))
        db_pairs[pair] += 1

    print("\nMatches by database pair:")
    for (db_a, db_b), count in sorted(db_pairs.items(), key=lambda x: -x[1]):
        print(f"  {db_a} <-> {db_b}: {count}")

    # Method breakdown
    methods = Counter()
    for match in matches:
        for method in match.get("matching_methods", []):
            methods[method] += 1

    print("\nMatches by detection method (may have multiple per match):")
    for method, count in sorted(methods.items(), key=lambda x: -x[1]):
        print(f"  {method}: {count}")

    # Score distribution
    scores = [m["overall_similarity_score"] for m in matches]
    if scores:
        avg_score = sum(scores) / len(scores)
        max_score = max(scores)
        min_score = min(scores)
        print(f"\nSimilarity score distribution:")
        print(f"  Minimum: {min_score}")
        print(f"  Maximum: {max_score}")
        print(f"  Average: {round(avg_score, 1)}")

    # Top matches
    print("\n" + "=" * 80)
    print("TOP 10 HIGHEST SIMILARITY MATCHES")
    print("=" * 80)
    for i, match in enumerate(matches[:10], 1):
        print(f"\n{i}. Score: {match['overall_similarity_score']} "
              f"({match['similarity_category']})")
        print(f"   {match['database_a']}: {match['model_id_a']} "
              f"({match['model_name_a'][:40]}...)")
        print(f"   {match['database_b']}: {match['model_id_b']} "
              f"({match['model_name_b'][:40]}...)")
        if match.get("evidence"):
            for evidence in match["evidence"][:2]:
                print(f"   - {evidence}")

    # Categorization details
    print("\n" + "=" * 80)
    print("CATEGORIZATION DETAILS")
    print("=" * 80)

    likely_same = [m for m in matches if m["similarity_category"] == "likely_same_model"]
    probable_same = [m for m in matches if m["similarity_category"] == "probable_same_model"]
    potentially_similar = [m for m in matches if m["similarity_category"] == "potentially_similar"]
    weak_connection = [m for m in matches if m["similarity_category"] == "weak_connection"]

    if likely_same:
        print(f"\nLikely Same Model ({len(likely_same)} matches):")
        print("These are very high confidence matches - almost certainly the same model")
        print("in different databases.")
        for match in likely_same[:5]:
            print(f"  - {match['database_a']}:{match['model_id_a']} "
                  f"<-> {match['database_b']}:{match['model_id_b']}")

    if probable_same:
        print(f"\nProbable Same Model ({len(probable_same)} matches):")
        print("Strong confidence - likely the same model with high matching evidence.")
        for match in probable_same[:5]:
            print(f"  - {match['database_a']}:{match['model_id_a']} "
                  f"<-> {match['database_b']}:{match['model_id_b']}")

    if potentially_similar:
        print(f"\nPotentially Similar ({len(potentially_similar)} matches):")
        print("Moderate confidence - some connection found, warrants manual review.")
        print(f"  Showing first 10 of {len(potentially_similar)}...")
        for match in potentially_similar[:10]:
            print(f"  - {match['database_a']}:{match['model_id_a']} "
                  f"<-> {match['database_b']}:{match['model_id_b']}")

    if weak_connection:
        print(f"\nWeak Connection ({len(weak_connection)} matches):")
        print("Low confidence - slight indication of connection, likely false positives.")
        print(f"  Showing first 5 of {len(weak_connection)}...")
        for match in weak_connection[:5]:
            print(f"  - {match['database_a']}:{match['model_id_a']} "
                  f"<-> {match['database_b']}:{match['model_id_b']}")


def save_detailed_report(matches, report_path):
    """Save a detailed text report of all matches."""
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with report_path.open("w", encoding="utf-8") as f:
        f.write("COMPREHENSIVE CROSS-DATABASE MODEL MATCHING REPORT\n")
        f.write("=" * 80 + "\n\n")

        f.write("Summary Statistics\n")
        f.write("-" * 80 + "\n")
        f.write(f"Total matches found: {len(matches)}\n\n")

        # Categories
        categories = Counter(m["similarity_category"] for m in matches)
        f.write("Matches by Category:\n")
        for category, count in sorted(categories.items(), key=lambda x: -x[1]):
            percentage = round(100 * count / len(matches), 1)
            f.write(f"  {category}: {count} ({percentage}%)\n")

        f.write("\n" + "=" * 80 + "\n")
        f.write("DETAILED MATCH INFORMATION\n")
        f.write("=" * 80 + "\n\n")

        for i, match in enumerate(matches, 1):
            f.write(f"Match #{i}\n")
            f.write("-" * 80 + "\n")
            f.write(f"Similarity Score: {match['overall_similarity_score']}\n")
            f.write(f"Category: {match['similarity_category']}\n")
            f.write(f"Detection Methods: {', '.join(match['matching_methods'])}\n")
            f.write(f"\nModel A:\n")
            f.write(f"  Database: {match['database_a']}\n")
            f.write(f"  Model ID: {match['model_id_a']}\n")
            f.write(f"  Model Name: {match['model_name_a']}\n")
            f.write(f"  Publication: {match['publication_title_a']}\n")
            f.write(f"  Year: {match['publication_year_a']}\n")
            f.write(f"  Publication IDs: {match['publication_ids_a']}\n")
            f.write(f"  Structure: {match['model_structure_a']}\n")
            f.write(f"\nModel B:\n")
            f.write(f"  Database: {match['database_b']}\n")
            f.write(f"  Model ID: {match['model_id_b']}\n")
            f.write(f"  Model Name: {match['model_name_b']}\n")
            f.write(f"  Publication: {match['publication_title_b']}\n")
            f.write(f"  Year: {match['publication_year_b']}\n")
            f.write(f"  Publication IDs: {match['publication_ids_b']}\n")
            f.write(f"  Structure: {match['model_structure_b']}\n")
            f.write(f"\nEvidence:\n")
            if match.get("evidence"):
                for evidence in match["evidence"]:
                    f.write(f"  - {evidence}\n")
            else:
                f.write("  (No detailed evidence)\n")
            f.write("\n")

    print(f"\nDetailed report saved to: {report_path}")


def main():
    """Run comprehensive cross-database analysis."""
    data_root = Path(__file__).resolve().parents[1] / "data"
    output_dir = data_root / "analysis"
    output_dir.mkdir(parents=True, exist_ok=True)

    csv_output = output_dir / "comprehensive_cross_database_matches.csv"
    report_output = output_dir / "comprehensive_cross_database_matches.txt"

    print("=" * 80)
    print("COMPREHENSIVE CROSS-DATABASE MODEL MATCHING ANALYSIS")
    print("=" * 80)
    print()

    # Run analysis
    analyzer = CrossDatabaseAnalyzer(data_root=data_root)
    matches = analyzer.run_comprehensive_analysis(output_path=csv_output)

    # Print statistics
    print_summary_statistics(matches)

    # Save detailed report
    if matches:
        save_detailed_report(matches, report_output)

    print("\n" + "=" * 80)
    print("Analysis Complete!")
    print("=" * 80)
    print(f"CSV results: {csv_output}")
    print(f"Text report: {report_output}")

    return 0 if matches else 1


if __name__ == "__main__":
    sys.exit(main())
