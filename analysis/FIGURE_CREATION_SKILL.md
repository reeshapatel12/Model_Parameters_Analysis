# Figure Creation Skill Guide

## Overview

This guide standardizes all figure creation across the Model Parameters Analysis project. All figures must follow these conventions for consistency, clarity, and reproducibility.

## Core Requirements

### 1. File Organization & Naming

**Location**: All figures saved to `/data/figures/`

**Naming Convention**:
```
level1_figure_f<number>_<description>.png
```

**Examples**:
- `level1_figure_f1_models_by_annotation.png`
- `level1_figure_f2_models_by_year_grouped.png`
- `level1_figure_f4b_average_structures_without_bmdb_species_outliers.png`

**Rules**:
- Use lowercase with underscores
- Include level/figure number at start
- Include descriptive name describing what graph shows
- **If modified from original**: Append `_<modification>` (e.g., `_without_outliers`, `_since_2000`, `_biomodels_curated`)
- When creating database-specific versions: Include database name in title (e.g., `_biomodels_curated`, `_jws`, `_vcell`)

### 2. Descriptive Titles

**Title Requirements**:
- **What it shows**: Clearly state what data the graph displays
- **Subsetting/Filtering**: If data is filtered, state this explicitly
- **Modifications**: Note any outlier removal, data exclusions, or transformations

**Examples - Good Titles**:
```
"Models by Year (1998-2024, BioModels Curated Only)"
"Average Structures by Publication Year - Outliers Removed"
"Model Distribution by Annotation Status (JWS Online Database)"
"Species Count Distribution - Without High-Value Outliers"
```

**Examples - Avoid**:
```
❌ "Annual Model Trends"  (too vague)
❌ "Species Distribution"  (doesn't mention outliers were removed)
❌ "Models"  (completely non-descriptive)
```

**Implementation**:
```python
title_text = "Models by Year (1998-2024, BioModels Curated Only)"
fig.suptitle(title_text, fontsize=14, fontweight='bold')
```

### 3. Color Scheme - Database Colors

**Database Color Mapping** (from `global_properties.py`):

| Database | Primary Color | Light Color | Variable |
|----------|---------------|-------------|----------|
| BioModels (BMDB) | `#0072B2` (Blue) | `#A5CEE4` | `"BMDB"` / `"BMDB curated"` |
| CellML | `#009E73` (Green) | `#A5DFD0` | `"CellML"` / `"CellML (Physiome)"` |
| JWS Online | `#CC79A7` (Magenta) | `#EBD0E2` | `"JWS"` |
| VCell | `#D55E00` (Orange) | `#F0BFA5` | `"VCDB"` / `"VCell"` |
| Neutral/Other | `#7C7B7B` (Gray) | — | `NEUTRAL_COLOR` |

**Usage in Code**:
```python
from global_properties import database_color, NEUTRAL_COLOR, DATABASE_COLORS

# Get color for a database
color = database_color("BMDB curated")  # Returns #0072B2

# Get light shade for stacked/grouped charts
light_color = database_color("CellML (Physiome)", light=True)  # Returns #A5DFD0

# For non-database colors
neutral = NEUTRAL_COLOR  # #7C7B7B
```

**Rules**:
- Always use `database_color()` function - never hardcode hex values
- Use light colors for "not annotated" or secondary categories in stacked charts
- Maintain color consistency across all figures
- Avoid introducing new colors without updating `global_properties.py`

### 4. Figure Captions

**Caption Structure**:
```
[Figure Description]. [Data Source Information]. [Collection Method/Date]. 
[Data Filtering/Exclusions]. [Additional Context].
```

**Required Elements**:

1. **What is shown** (brief)
   - "Total model records per database"
   - "Average number of annotated structures"
   - "Species count distribution"

2. **Source of data** (critical)
   - Which CSV/JSON files were used
   - Database inventories or metadata files
   - Example: "Data from /data/detailed_curated/model_inventory.csv"
   - Example: "Publication year data from /data/level2/model_metadata_by_model.csv"

3. **Data collection context**
   - When data was extracted (if relevant)
   - How publication years were determined
   - Which model origins are included
   - Example: "Using dcterms:created dates for BioModels curated models only"

4. **Filtering/Exclusions**
   - If outliers removed: state method and threshold
   - If subsets included: state which
   - If models excluded: explain why
   - Example: "BioModels models with species counts >500 excluded (n=3)"
   - Example: "Only models with download status='ok'"

5. **Coverage information**
   - Total models analyzed
   - Models with available data
   - Models excluded and why
   - Example: "1,096 of 1,096 curated BioModels assessed"

**Caption Example - Full**:
```python
caption = (
    "Total model records per database by year of creation. "
    "Data source: BioModels (dcterms:created for curated models only, "
    "n=1,096), CellML (PMR source-view file date, n=1,451), "
    "JWS (publication year, n=675), VCell (saved_date UTC, n=214). "
    "Records without a usable date were excluded from counts. "
    "Years shown: 1998-2024."
)
fig.text(0.5, -0.08, caption, ha='center', fontsize=10, wrap=True)
```

**Caption Example - Subsetting**:
```python
caption = (
    "Species count distribution for BioModels curated models. "
    "Data from /data/detailed_curated/model_structure_counts.csv. "
    "Models with download status='ok' (n=1,043 of 1,096). "
    "High-value outliers (species count >500) excluded: 3 models removed. "
    "Distribution shows remaining 1,040 models."
)
```

**Caption Example - Complex Filtering**:
```python
caption = (
    "Average structures per model by publication year. "
    "Data sources: Publication year from level1_database_overview files; "
    "structure counts from model_structure_counts.csv. "
    "Models assessed: BioModels curated (1,043), CellML (1,206), "
    "JWS (628), VCell (193). "
    "Outliers (species/reaction/compartment count >500) excluded per database. "
    "Only years with ≥3 models shown for statistical stability."
)
```

### 5. Standard Figure Properties

**Size & Resolution**:
```python
# Standard figure size (adjustable per needs)
fig = plt.figure(figsize=(12, 8))  # or (14, 10) for complex layouts

# Always use high DPI for publication quality
fig.savefig(output_path, dpi=180, bbox_inches='tight')
```

**Font Sizes**:
- **Title**: 14pt, bold
- **Axis labels**: 11-12pt
- **Tick labels**: 10pt
- **Legend**: 10pt
- **Caption**: 10pt

**Layout**:
```python
import matplotlib.pyplot as plt

fig = plt.figure(figsize=(12, 8))
ax = fig.add_subplot(111)

# ... plotting code ...

# Add descriptive title
fig.suptitle("Your Figure Title", fontsize=14, fontweight='bold')

# Add caption below plot
caption = "Your comprehensive caption here..."
fig.text(0.5, -0.10, caption, ha='center', fontsize=10, wrap=True)

# Save with tight bounding box
fig.savefig(output_path, dpi=180, bbox_inches='tight')
plt.close()
```

**Legend Requirements**:
- Use `matplotlib.patches.Patch` for database legend items
- Include legend if >1 database or category shown
- Position in best available location (usually upper right)
- Example:

```python
from matplotlib.patches import Patch

legend_elements = [
    Patch(facecolor=database_color("BMDB curated"), label="BioModels curated"),
    Patch(facecolor=database_color("JWS"), label="JWS Online"),
    Patch(facecolor=database_color("CellML (Physiome)"), label="CellML (Physiome)"),
    Patch(facecolor=database_color("VCell"), label="VCell"),
]
ax.legend(handles=legend_elements, loc='best', fontsize=10)
```

### 6. Data Validation

Before creating figure, validate:
- ✅ All data files are readable and not corrupt
- ✅ Expected columns exist in CSV files
- ✅ Row counts match expectations
- ✅ No unexpected null/empty values in key fields
- ✅ Years are in valid range (1990-2030)
- ✅ Counts are non-negative
- ✅ Database names match canonical aliases

**Example Validation**:
```python
def validate_data(rows, required_fields, name="data"):
    if not rows:
        raise ValueError(f"{name} is empty")
    
    for row in rows[:10]:  # Check first 10 rows
        for field in required_fields:
            if field not in row or not row[field].strip():
                raise ValueError(f"{name} missing '{field}' in row: {row}")
    
    print(f"✓ Validated {len(rows)} rows in {name}")
```

### 7. Script Structure Template

**Standard Script Layout**:
```python
#!/usr/bin/env python3
"""Generate Figure F#: [Short description]."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from global_properties import database_color, NEUTRAL_COLOR, DATABASE_COLORS

# Output path
OUTPUT = ROOT / "data/figures/level1_figure_f#_description.png"

# Constants
DATABASES = ["BMDB", "JWS", "CellML", "VCDB"]
MIN_MODELS_FOR_YEAR = 3

def read_csv(path: Path) -> list[dict[str, str]]:
    """Load CSV file with proper encoding."""
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))

def load_data() -> dict[str, list]:
    """Load and validate all required data."""
    # Load data files
    inventory = read_csv(ROOT / "data/detailed_curated/model_inventory.csv")
    
    # Validate
    if not inventory:
        raise ValueError("No inventory data found")
    
    print(f"✓ Loaded {len(inventory)} models")
    return {"inventory": inventory}

def create_figure(data: dict[str, list]) -> None:
    """Create and save figure."""
    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111)
    
    # Plotting code here
    
    # Title
    fig.suptitle("Descriptive Title", fontsize=14, fontweight='bold')
    
    # Legend
    legend_elements = [
        Patch(facecolor=database_color("BMDB curated"), label="BioModels"),
        Patch(facecolor=database_color("JWS"), label="JWS"),
    ]
    ax.legend(handles=legend_elements, loc='best')
    
    # Caption
    caption = (
        "What this shows. Data from [SOURCE]. Method: [HOW]. "
        "Coverage: [HOW MANY]. Filtering: [WHAT EXCLUDED]."
    )
    fig.text(0.5, -0.10, caption, ha='center', fontsize=10, wrap=True)
    
    # Save
    fig.savefig(OUTPUT, dpi=180, bbox_inches='tight')
    plt.close()
    print(f"✓ Saved figure to {OUTPUT}")

if __name__ == "__main__":
    data = load_data()
    create_figure(data)
    print("Done!")
```

## Common Patterns

### Pattern 1: Stacked Bar Chart by Database

```python
# Data structure
annual_counts = {
    "BMDB": {2020: 45, 2021: 52, ...},
    "JWS": {2020: 12, 2021: 15, ...},
    "CellML": {2020: 30, 2021: 28, ...},
    "VCDB": {2020: 8, 2021: 10, ...},
}

years = sorted(set(y for counts in annual_counts.values() for y in counts.keys()))

fig, ax = plt.subplots(figsize=(12, 6))
width = 0.6
bottom = np.zeros(len(years))

for database in ["BMDB", "JWS", "CellML", "VCDB"]:
    counts = annual_counts[database]
    values = [counts.get(y, 0) for y in years]
    ax.bar(years, values, width, label=database, 
           color=database_color(database), bottom=bottom)
    bottom += values

ax.set_xlabel("Year", fontsize=12)
ax.set_ylabel("Model Count", fontsize=12)
fig.suptitle("Models by Year (Stacked by Database)", fontsize=14, fontweight='bold')
```

### Pattern 2: Grouped Bar Chart

```python
fig, ax = plt.subplots(figsize=(12, 6))
width = 0.2
x = np.arange(len(years))

for i, database in enumerate(["BMDB", "JWS", "CellML", "VCDB"]):
    counts = annual_counts[database]
    values = [counts.get(y, 0) for y in years]
    ax.bar(x + i*width, values, width, label=database,
           color=database_color(database))

ax.set_xticks(x + width * 1.5)
ax.set_xticklabels(years, rotation=45)
ax.set_xlabel("Year", fontsize=12)
ax.set_ylabel("Model Count", fontsize=12)
fig.suptitle("Models by Year (Grouped by Database)", fontsize=14, fontweight='bold')
```

### Pattern 3: Distribution Histogram with Outlier Indication

```python
# Data with outliers identified
values = [...]  # species counts
outlier_threshold = 500
outliers = sum(1 for v in values if v > outlier_threshold)
non_outliers = [v for v in values if v <= outlier_threshold]

fig, ax = plt.subplots(figsize=(10, 6))
ax.hist(non_outliers, bins=30, color=database_color("BMDB"), alpha=0.7)

# Add text annotation
ax.text(0.95, 0.95, f"Outliers removed: {outliers} models\n(species count >{outlier_threshold})",
        transform=ax.transAxes, fontsize=10, verticalalignment='top',
        horizontalalignment='right', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

fig.suptitle("Species Distribution - Outliers Removed", fontsize=14, fontweight='bold')
```

### Pattern 4: Multi-Panel Figure

```python
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Panel A
ax = axes[0, 0]
ax.plot(data_x, data_y1, color=database_color("BMDB"), marker='o')
ax.set_title("Panel A: BioModels", fontsize=12)

# Panel B
ax = axes[0, 1]
ax.plot(data_x, data_y2, color=database_color("JWS"), marker='s')
ax.set_title("Panel B: JWS", fontsize=12)

# ... panels C and D ...

fig.suptitle("Multi-panel Overview Figure", fontsize=14, fontweight='bold')
plt.tight_layout()
fig.savefig(OUTPUT, dpi=180, bbox_inches='tight')
```

## Quality Checklist

Before saving any figure, verify:

- ✅ **Title is descriptive** - States what graph shows and any subsetting
- ✅ **Colors correct** - Uses colors from `global_properties.py`
- ✅ **Data validated** - All inputs checked for correctness
- ✅ **Source documented** - Caption includes data file paths
- ✅ **Coverage stated** - How many total/filtered/excluded models
- ✅ **Filtering explained** - If outliers/subsets removed, state why
- ✅ **Legend included** - For multi-category figures
- ✅ **DPI=180** - High quality for printing/presentation
- ✅ **Font readable** - All text ≥10pt
- ✅ **Figure named** - Follows naming convention with descriptive parts
- ✅ **Saved to /data/figures/** - Correct location
- ✅ **No hardcoded colors** - Uses database_color() function
- ✅ **Tight layout** - `bbox_inches='tight'` used in savefig()
- ✅ **plt.close()** - Called after savefig() to prevent memory leak
- ✅ **Reproducible** - Script documents all data sources and transformations

## Recent Figures Reference

### Existing Figures & Their Patterns

1. **F1: Models by Annotation** - Stacked bar chart showing models with/without annotations
   - Files: BioModels, CellML, JWS, VCell
   - Pattern: Stacked bars with color for status
   - Key: Uses light colors for "not annotated"

2. **F2: Models by Year** - Annual model count trends
   - Multiple variants: stacked, grouped, with/without JWS
   - Pattern: Time series bar charts
   - Key: Shows all variants of same underlying data

3. **F3: Average Structures by Year** - Publication year trends
   - Multiple variants: by database, pooled, with/without outliers
   - Pattern: Line/bar chart across years
   - Key: Demonstrates outlier handling and filtering

4. **F4: Average Structures** - Overall structure statistics
   - Variants: with/without outliers
   - Pattern: Box plot or bar chart by database
   - Key: Shows effect of outlier removal on representation

5. **F5: Completeness** - Element annotation and unit coverage
   - Complex multi-panel figure
   - Pattern: Stacked bar chart showing coverage states
   - Key: Shows assessed vs unassessed models

6. **F6-F7: Species Distribution** - Distribution of species per model
   - Variants: with and without outliers
   - Pattern: Histogram
   - Key: Demonstrates how outlier removal changes story

## Notes for Updates

### When Updating Existing Figures:

1. Keep original figure with descriptive name
2. Create new variant with modification in name (e.g., `_without_outliers`, `_since_2000`)
3. Update both captions to reflect differences
4. Document what changed and why in comments
5. Ensure both use same color scheme and styling

### When Adding New Figures:

1. Use next sequential figure number
2. Create script in `/analysis/plot_level1_figure_f#.py`
3. Follow template structure from this skill guide
4. Add comprehensive docstring and comments
5. Include all data validation
6. Document all assumptions

### Color Consistency:

- Never introduce new colors
- Always use `database_color()` for database colors
- Use `NEUTRAL_COLOR` for non-database content
- If new color needed, update `global_properties.py` first
- Ensure colorblind-friendly palette (all colors tested)

## Related Files

- **global_properties.py** - Database colors and aliases
- **data/figures/** - Output directory for all figures
- **analysis/plot_*.py** - Figure creation scripts
- **data/level1/** - Base data for most figures
- **data/level2/** - Metadata and computed statistics
- **data/detailed_*/model_inventory.csv** - Source model counts
- **data/detailed_*/model_structure_counts.csv** - Structure statistics
- **data/*/model_metadata_by_model.csv** - Per-model metadata

---

**Last Updated**: 2026-12-07  
**Status**: Active - Use for all figure creation
