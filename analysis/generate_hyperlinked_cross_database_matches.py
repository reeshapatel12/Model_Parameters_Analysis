#!/usr/bin/env python3
"""Generate hyperlinked cross-database model matching spreadsheet.

Creates a human-readable markdown and HTML spreadsheet with direct links to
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

# Database URL patterns for model pages
URL_PATTERNS = {
    "BioModels (Curated)": "https://www.biomodels.org/model/download/{model_id}",
    "JWS Online": "https://jjj.biochem.sun.ac.za/models/{model_id}/sbml/?download=1",
    "Physiome (CellML)": "https://models.physiomeproject.org/exposure/{model_id}",
    "VCell": "https://vcell-dev.cam.uchc.edu/api/v0/model/{model_id}",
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
    model_name = match["model_name"]
    score = match["score"]
    url = match["url"]
    
    # Truncate long names
    display_name = model_name[:40] + "..." if len(model_name) > 40 else model_name
    return f"[{model_id}: {display_name}]({url}) (score: {score:.1f})"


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
                    links = "; ".join(format_match_link(m, target_db) for m in target_matches)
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


def generate_html_table(grouped_matches: dict) -> str:
    """Generate interactive HTML table."""
    html_lines = [
        "<!DOCTYPE html>",
        "<html lang='en'>",
        "<head>",
        "  <meta charset='UTF-8'>",
        "  <meta name='viewport' content='width=device-width, initial-scale=1.0'>",
        "  <title>Cross-Database Model Matches</title>",
        "  <style>",
        "    body { font-family: Arial, sans-serif; margin: 20px; }",
        "    h1 { color: #333; }",
        "    table { border-collapse: collapse; width: 100%; margin: 20px 0; }",
        "    th, td { border: 1px solid #ddd; padding: 10px; text-align: left; }",
        "    th { background-color: #0072B2; color: white; }",
        "    tr:nth-child(even) { background-color: #f9f9f9; }",
        "    a { color: #0072B2; text-decoration: none; }",
        "    a:hover { text-decoration: underline; }",
        "    .score-high { color: #009E73; font-weight: bold; }",
        "    .score-medium { color: #D55E00; }",
        "    .score-low { color: #CC79A7; }",
        "    .database-bmdb { background-color: #f0f8ff; }",
        "    .database-jws { background-color: #f0ffe0; }",
        "    .database-cellml { background-color: #fffacd; }",
        "    .database-vcell { background-color: #ffe4b5; }",
        "  </style>",
        "</head>",
        "<body>",
        "  <h1>Cross-Database Model Matches with Hyperlinks</h1>",
        "  <p><strong>Tip:</strong> Click model names to view on original database.</p>",
        "  <p><strong>Score interpretation:</strong> 95-100 = likely same, 85-94 = strong, "
        "70-84 = moderate, 50-69 = weak.</p>",
    ]
    
    # Group by primary database
    databases = sorted(set(db for (db, _) in grouped_matches.keys()))
    
    for primary_db in databases:
        db_class = f"database-{DISPLAY_NAMES.get(primary_db, primary_db).lower()}"
        html_lines.append(f"  <h2>{DISPLAY_NAMES.get(primary_db, primary_db)} Models</h2>")
        html_lines.append("  <table>")
        
        # Header
        target_dbs = [db for db in databases if db != primary_db]
        header_cells = ["Model ID"] + [DISPLAY_NAMES.get(db, db) for db in target_dbs]
        html_lines.append("    <tr>")
        for cell in header_cells:
            html_lines.append(f"      <th>{cell}</th>")
        html_lines.append("    </tr>")
        
        # Rows
        primary_matches = {
            (db, model_id): matches
            for (db, model_id), matches in grouped_matches.items()
            if db == primary_db
        }
        
        for (_, model_id), matches_dict in sorted(primary_matches.items()):
            html_lines.append(f"    <tr class='{db_class}'>")
            html_lines.append(f"      <td><strong>{model_id}</strong></td>")
            
            for target_db in target_dbs:
                target_matches = matches_dict.get(target_db, [])
                if target_matches:
                    target_matches = sorted(target_matches, key=lambda x: x["score"], reverse=True)
                    
                    links_html = []
                    for m in target_matches:
                        score_class = (
                            "score-high" if m["score"] >= 90
                            else "score-medium" if m["score"] >= 70
                            else "score-low"
                        )
                        link = (
                            f"<a href='{m['url']}'>{m['model_id']}</a> "
                            f"<span class='{score_class}'>({m['score']:.0f}%)</span>"
                        )
                        links_html.append(link)
                    
                    html_lines.append(f"      <td>{'<br>'.join(links_html)}</td>")
                else:
                    html_lines.append("      <td>—</td>")
            
            html_lines.append("    </tr>")
        
        html_lines.append("  </table>")
    
    html_lines.extend([
        "",
        "  <p><small>Generated from optimized cross-database matching.</small></p>",
        "</body>",
        "</html>",
    ])
    
    return "\n".join(html_lines)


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
    
    # Generate HTML
    print("Generating HTML table...", file=sys.stderr)
    html_output = ROOT / "data/analysis/CROSS_DATABASE_MATCHES_HYPERLINKED.html"
    with open(html_output, "w", encoding="utf-8") as f:
        f.write(generate_html_table(grouped))
    print(f"✓ Saved HTML to {html_output}", file=sys.stderr)
    
    # Print summary
    print(f"\nGenerated {len(grouped)} primary models with matches", file=sys.stderr)
    print(f"Total match records: {len(matches)}", file=sys.stderr)
    print("\nOutputs:", file=sys.stderr)
    print(f"  - {markdown_output}", file=sys.stderr)
    print(f"  - {csv_output}", file=sys.stderr)
    print(f"  - {html_output}", file=sys.stderr)


if __name__ == "__main__":
    main()
