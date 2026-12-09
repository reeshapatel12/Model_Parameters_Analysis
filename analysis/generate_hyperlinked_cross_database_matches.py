#!/usr/bin/env python3
"""Generate hyperlinked cross-database model matching spreadsheet.

Creates a human-readable markdown with direct links to
original database pages for each matched model, organized by database pair.
Includes similarity scores for each potential match.

Format example:
- BioModels model → [JWS models with scores] | [CellML models with scores]
- JWS model → [BioModels models with scores] | [CellML models with scores]
"""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from references import DATABASE_URLS

# Database URL patterns for model pages (not download links)
URL_PATTERNS = {
    "BioModels (Curated)": "https://www.biomodels.org/model/{model_id}",
    "JWS Online": "https://jjj.biochem.sun.ac.za/models/{model_id}",
    "Physiome (CellML)": "https://models.physiomeproject.org/exposure/{model_id}",
    "VCell": "https://vcell-dev.cam.uchc.edu/api/v0/biomodel/{model_id}",
}

DISPLAY_NAMES = {
    "BioModels (Curated)": "BioModels",
    "Physiome (CellML)": "CellML",
    "JWS Online": "JWS",
    "VCell": "VCell",
}


def get_model_url(database: str, model_id: str) -> str:
    """Generate URL for model page."""
    pattern = URL_PATTERNS.get(database)
    if not pattern:
        return f"#{model_id}"  # Fallback to anchor
    return pattern.format(model_id=model_id)


def group_matches_by_primary_model(matches: list[dict]) -> dict:
    """Group matches by primary model for each database pair orientation."""
    grouped = defaultdict(lambda: defaultdict(list))

    for row in matches:
        db_a = row["database_a"]
        model_id_a = row["model_id_a"]
        model_name_a = row["model_name_a"]
        
        db_b = row["database_b"]
        model_id_b = row["model_id_b"]
        model_name_b = row["model_name_b"]
        
        score = float(row.get("similarity_score", 0))
        
        # Store match indexed by (database_a, model_id_a)
        key = (db_a, model_id_a)
        grouped[key][db_b].append({
            "model_id": model_id_b,
            "model_name": model_name_b,
            "score": score,
            "url": get_model_url(db_b, model_id_b),
        })

    return grouped


def format_match_link(match: dict, database: str) -> str:
    """Format a single match as markdown link with score."""
    model_id = match["model_id"]
    score = match["score"]
    url = match["url"]
    
    return f"[{model_id}]({url}) (score: {score:.1f})"


def generate_markdown_table(grouped_matches: dict) -> str:
    """Generate markdown table with hyperlinked matches."""
    lines = [
        "# Cross-Database Model Matches with Hyperlinks",
        "",
        "## Overview",
        "",
        "This table shows potential duplicate model records across databases,",
        "with direct links to each model page and similarity scores.",
        "",
        "**Similarity Score Interpretation**:",
        "- 95-100: Likely same model (exact title/year match)",
        "- 85-94: Strong similarity (publication linked, high text similarity)",
        "- 70-84: Moderate similarity (some evidence of connection)",
        "- 50-69: Weak similarity (requires human review)",
        "",
        "---",
        "",
    ]

    # Collect all database pairs
    all_databases = set()
    for (db_a, _), matches_dict in grouped_matches.items():
        all_databases.add(db_a)
        all_databases.update(matches_dict.keys())
    
    databases = sorted(all_databases)
    
    # Generate table for each primary database
    for primary_db in databases:
        lines.append(f"## {DISPLAY_NAMES.get(primary_db, primary_db)} Models")
        lines.append("")
        
        # Filter to matches from this primary database
        primary_matches = {
            (db, model_id): matches
            for (db, model_id), matches in grouped_matches.items()
            if db == primary_db
        }
        
        if not primary_matches:
            lines.append("*No matches found.*")
            lines.append("")
            continue
        
        # Sort by number of matches (descending)
        sorted_matches = sorted(
            primary_matches.items(),
            key=lambda x: sum(len(v) for v in x[1].values()),
            reverse=True,
        )
        
        # Build table header
        header_cells = ["Primary Model"]
        for target_db in databases:
            if target_db == primary_db:
                continue
            header_cells.append(DISPLAY_NAMES.get(target_db, target_db))
        
        # Add header and separator
        lines.append("| " + " | ".join(header_cells) + " |")
        lines.append("| " + " | ".join(["---"] * len(header_cells)) + " |")
        
        # Create rows
        for (_, model_id), matches_by_db in sorted_matches:
            # Build row: | primary model | database B matches | database C matches | ...
            cells = [model_id]
            
            for target_db in databases:
                if target_db == primary_db:
                    continue
                
                target_matches = matches_by_db.get(target_db, [])
                if target_matches:
                    # Sort by score descending
                    target_matches = sorted(target_matches, key=lambda x: x["score"], reverse=True)
                    # Format as comma-separated list (works in markdown tables)
                    links = ", ".join(format_match_link(m, target_db) for m in target_matches)
                    cells.append(links)
                else:
                    cells.append("—")
            
            lines.append("| " + " | ".join(cells) + " |")
        
        lines.append("")
    
    return "\n".join(lines)


def generate_csv_flat(grouped_matches: dict) -> str:
    """Generate flat CSV suitable for spreadsheets."""
    lines = [
        "Primary_Database,Primary_Model_ID,"
        "JWS_Matches,CellML_Matches,VCell_Matches,"
        "Total_Matches,Best_Match_Score"
    ]
    
    for (db_a, model_id_a), matches_dict in sorted(grouped_matches.items()):
        jws_matches = "; ".join(
            f"{m['model_id']} ({m['score']:.0f}%)"
            for m in sorted(matches_dict.get("JWS Online", []), 
                           key=lambda x: x["score"], reverse=True)
        ) or "—"
        
        cellml_matches = "; ".join(
            f"{m['model_id']} ({m['score']:.0f}%)"
            for m in sorted(matches_dict.get("Physiome (CellML)", []), 
                           key=lambda x: x["score"], reverse=True)
        ) or "—"
        
        vcell_matches = "; ".join(
            f"{m['model_id']} ({m['score']:.0f}%)"
            for m in sorted(matches_dict.get("VCell", []), 
                           key=lambda x: x["score"], reverse=True)
        ) or "—"
        
        total = sum(len(v) for v in matches_dict.values())
        best_score = max(
            (m["score"] for v in matches_dict.values() for m in v),
            default=0,
        )
        
        db_display = DISPLAY_NAMES.get(db_a, db_a)
        lines.append(
            f"{db_display},{model_id_a},{jws_matches},{cellml_matches},"
            f"{vcell_matches},{total},{best_score:.1f}"
        )
    
    return "\n".join(lines)


def main():
    """Generate hyperlinked cross-database matches."""
    matches_file = ROOT / "data/analysis/optimized_cross_database_matches.csv"
    
    if not matches_file.exists():
        print(f"Error: {matches_file} not found", file=sys.stderr)
        sys.exit(1)
    
    print("Loading matches...", file=sys.stderr)
    with open(matches_file, newline="", encoding="utf-8-sig") as f:
        matches = list(csv.DictReader(f))
    
    print(f"Loaded {len(matches)} matches", file=sys.stderr)
    
    print("Grouping matches by primary model...", file=sys.stderr)
    grouped = group_matches_by_primary_model(matches)
    
    # Generate markdown
    print("Generating markdown table...", file=sys.stderr)
    markdown_output = ROOT / "data/analysis/CROSS_DATABASE_MATCHES_HYPERLINKED.md"
    with open(markdown_output, "w", encoding="utf-8") as f:
        f.write(generate_markdown_table(grouped))
    print(f"✓ Saved markdown to {markdown_output}", file=sys.stderr)
    
    # Generate CSV
    print("Generating CSV table...", file=sys.stderr)
    csv_output = ROOT / "data/analysis/cross_database_matches_flat.csv"
    with open(csv_output, "w", encoding="utf-8") as f:
        f.write(generate_csv_flat(grouped))
    print(f"✓ Saved CSV to {csv_output}", file=sys.stderr)
    
    # Print summary
    print(f"\nGenerated {len(grouped)} primary models with matches", file=sys.stderr)
    print(f"Total match records: {len(matches)}", file=sys.stderr)
    print("\nOutputs:", file=sys.stderr)
    print(f"  - {markdown_output}", file=sys.stderr)
    print(f"  - {csv_output}", file=sys.stderr)


if __name__ == "__main__":
    main()
