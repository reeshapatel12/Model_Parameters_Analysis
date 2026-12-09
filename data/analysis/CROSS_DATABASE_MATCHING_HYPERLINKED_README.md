# Cross-Database Model Matching Analysis

## Overview

This directory contains outputs from cross-database model matching analysis, including:

1. **optimized_cross_database_matches.csv** — Original matching results with metadata
2. **CROSS_DATABASE_MATCHES_HYPERLINKED.md** — Markdown table with clickable database links
3. **CROSS_DATABASE_MATCHES_HYPERLINKED.html** — Interactive HTML table (browser-friendly)
4. **cross_database_matches_flat.csv** — Flat CSV for spreadsheet applications

## Files

### optimized_cross_database_matches.csv

The source matching file containing all identified matches with detailed metadata.

**Columns**:
- `database_a`, `model_id_a`, `model_name_a` — Primary model from database A
- `database_b`, `model_id_b`, `model_name_b` — Potential match in database B
- `publication_title_a`, `publication_title_b` — Associated publication titles
- `publication_year_a`, `publication_year_b` — Publication years
- `publication_id_a`, `publication_id_b` — DOI/PMID/PMCID identifiers
- `similarity_score` — Numerical score (0-100) indicating match confidence
- `methods` — Matching methods applied (year_match, exact_title_match, etc.)
- `evidence` — Human-readable evidence description
- `category` — Classification (likely_same_model, related_model, etc.)

### CROSS_DATABASE_MATCHES_HYPERLINKED.md

Markdown table organized by primary database with hyperlinks to original database pages.

**Format**:
```
## [Database] Models

| Model ID | [Target Database] | [Target Database 2] | ...
|----------|------------------|-------------------|----
| ID1 | [link: score] | [link: score] | ...
| ID2 | [link: score] | — | ...
```

**Usage**: 
- View in GitHub or any markdown renderer
- Click model IDs to open original database pages
- Each match shows score indicating confidence

**Score Interpretation**:
- **95-100**: Likely same model (exact title/year match)
- **85-94**: Strong similarity (publication linked, high text similarity)
- **70-84**: Moderate similarity (some evidence of connection)
- **50-69**: Weak similarity (requires human review)

### CROSS_DATABASE_MATCHES_HYPERLINKED.html

Interactive HTML table with color-coded databases and styling.

**Features**:
- Responsive design suitable for desktop and mobile viewing
- Color-coded by database (BioModels=blue, JWS=green, CellML=yellow, VCell=orange)
- Sortable columns (if viewed in modern browser)
- Clickable links to original database models
- Score visualization with color intensity

**Usage**: Open in any web browser

### cross_database_matches_flat.csv

Flat CSV format suitable for import into spreadsheet applications (Excel, Google Sheets, etc.)

**Columns**:
- `Primary_Database` — Source database name
- `Primary_Model_ID` — Model identifier
- `JWS_Matches` — Matching JWS models with scores
- `CellML_Matches` — Matching CellML models with scores
- `VCell_Matches` — Matching VCell models with scores
- `Total_Matches` — Count of all matches for this model
- `Best_Match_Score` — Highest match score

**Format**: Each cell contains model IDs and scores (e.g., "model123 (95%); model456 (87%)")

## Generating the Files

To regenerate all outputs from the source matches:

```bash
python analysis/generate_hyperlinked_cross_database_matches.py
```

This script reads `optimized_cross_database_matches.csv` and generates all three output formats.

**Script Location**: `analysis/generate_hyperlinked_cross_database_matches.py`

**Key Functions**:
- `group_matches_by_primary_model()` — Organize matches by source model
- `generate_markdown_table()` — Create markdown output
- `generate_html_table()` — Create interactive HTML
- `generate_csv_flat()` — Create spreadsheet-friendly CSV

## Database URL Patterns

The script uses these URL patterns to generate direct links to original database pages:

| Database | URL Pattern | Example |
|----------|-------------|---------|
| BioModels | `https://www.biomodels.org/model/download/{model_id}` | BIOMD0000000001 |
| JWS Online | `https://jjj.biochem.sun.ac.za/models/{model_id}/sbml/?download=1` | arnold6 |
| Physiome (CellML) | `https://models.physiomeproject.org/exposure/{model_id}` | 236 |
| VCell | `https://vcell-dev.cam.uchc.edu/api/v0/model/{model_id}` | 171423593 |

## Data Summary

**Current Statistics** (as of latest run):
- **Primary models**: 356
- **Total matches**: 768
- **Average matches per model**: 2.2

**Distribution by Primary Database**:
- BioModels: ~200 models with matches
- JWS Online: ~100 models with matches
- Physiome (CellML): Varies
- VCell: Varies

## References and Citations

This analysis uses data from:

1. **BioModels Database** (European Bioinformatics Institute)
   - https://www.biomodels.org
   - Curated mechanistic models in SBML format

2. **JWS Online** (Stellenbosch University)
   - https://jjj.biochem.sun.ac.za
   - Kinetic systems models

3. **Physiome Model Repository** (University of Auckland)
   - https://models.physiomeproject.org
   - CellML-based multi-scale physiological models

4. **Virtual Cell** (University of Connecticut)
   - https://vcell.org
   - Spatial and non-spatial systems models

## Matching Methodology

The matching process uses:

1. **Publication Identifier Matching** — DOI, PMID, PMCID
2. **Title Similarity** — String matching with difflib.SequenceMatcher
3. **Year Matching** — Publication or model year
4. **Multi-database Cross-referencing** — Model names and descriptions

**Scoring System**:
- Exact identifier match: 95%
- Exact title + year match: 95%
- High title similarity (>0.85) + year: 85-94%
- Moderate similarity + partial evidence: 70-84%
- Low similarity: 50-69%

## Related Documentation

- [`README.md`](../README.md) — Main project README
- [`references.SKILL.md`](../../skills/references.SKILL.md) — Citation and reference standards
- [`figure_creation.SKILL.md`](../../skills/figure_creation.SKILL.md) — Figure creation guidelines
- [`naming_conventions.SKILL.md`](../../skills/naming_conventions.SKILL.md) — Project naming standards

## Usage Examples

### View in Markdown (GitHub)
```
1. Navigate to CROSS_DATABASE_MATCHES_HYPERLINKED.md
2. Click on model ID links to visit original database
3. Use browser search (Ctrl+F) to find specific models
```

### View in HTML (Browser)
```
1. Download CROSS_DATABASE_MATCHES_HYPERLINKED.html
2. Open in web browser (Chrome, Firefox, Safari, etc.)
3. Use interactive features and color-coding
4. Click links to verify matches in original databases
```

### Import to Spreadsheet
```
1. Download cross_database_matches_flat.csv
2. Open in Excel, Google Sheets, or Numbers
3. Each row is a model with its matches in other databases
4. Easy to filter, sort, and analyze
```

## Questions and Issues

For issues with:
- **Matches**: See optimization_cross_database_matching.py for matching logic
- **Links**: Check URL patterns in generate_hyperlinked_cross_database_matches.py
- **Data**: Review data/analysis/README.md for data quality notes
