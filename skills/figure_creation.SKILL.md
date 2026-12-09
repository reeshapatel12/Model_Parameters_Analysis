# Skill: Create Figures with Consistent Styling and Complete Documentation

## Overview

This skill standardizes figure creation across the Model Parameters Analysis project. All figures must follow these conventions to ensure consistency, clarity, and reproducibility.

## Purpose

- **Consistency**: All figures use same colors, sizing, fonts, and naming
- **Clarity**: Descriptive titles and complete captions explain what each figure shows
- **Reproducibility**: Scripts are structured for easy understanding and modification
- **Documentation**: Data sources and methods are explicitly documented
- **Quality**: Pre-save checklist prevents common issues

## When to Use

- Creating ANY new figure (bar chart, line plot, histogram, etc.)
- Updating existing figures with new data
- Modifying figure properties (colors, titles, captions)
- Troubleshooting figure issues

## Key Components

### 1. File Naming
```
level1_figure_f<number>_<description>[_<modification>].png
```

**Examples**:
- `level1_figure_f2_models_by_year_grouped.png`
- `level1_figure_f4b_average_structures_without_outliers.png`
- `level1_figure_f3b_average_structures_by_publication_year_jws.png`

### 2. Descriptive Title (Always Include)
State:
- **What it shows** - "Models by Year", "Species Distribution", etc.
- **Subsetting/Filtering** - "BioModels Curated Only", "Since 2000", "JWS Database"
- **Modifications** - "Outliers Removed", "Grouped by Database"

**Example**:
```
"Models by Year (1998-2024, BioModels Curated Only)"
"Species Distribution - Outliers Removed (Species > 500)"
"Average Structures by Publication Year - Pooled Across All Databases"
```

### 3. Database Colors (Use `database_color()` - Never Hardcode)

```python
from global_properties import database_color, NEUTRAL_COLOR

# Primary colors
color = database_color("BMDB curated")  # #0072B2 (Blue)
color = database_color("JWS")           # #CC79A7 (Magenta)
color = database_color("CellML (Physiome)")  # #009E73 (Green)
color = database_color("VCell")         # #D55E00 (Orange)

# Light colors (for "not annotated" or secondary categories)
light = database_color("BMDB curated", light=True)  # #A5CEE4

# Neutral color for non-database content
neutral = NEUTRAL_COLOR  # #7C7B7B (Gray)
```

### 4. Complete Caption

Required elements:

1. **What is shown** (brief description)
2. **Data source** (human-readable description, NOT full file paths)
3. **Collection method** (how years/dates determined)
4. **Filtering/exclusions** (what was removed and why)
5. **Coverage** (how many total/assessed/excluded models)

**Data Source Description Guidelines**:
- Use human-readable descriptions instead of full file paths
- Example: "Model inventory for curated BioModels" instead of "/data/detailed_curated/model_inventory.csv"
- Include context: "Annual model count statistics" instead of "/data/level1/year_distributions.csv"

**Algorithm Names**:
- Always fully describe algorithms instead of using abbreviations
- Provide reference or brief explanation
- Example: "Linear least-squares regression with 95% confidence interval"
  instead of "Linear fit with 95% CI"
- Example: "Locally-weighted scatterplot smoothing (LOWESS) curve"
  instead of "LOWESS curve"

**Year Formatting**:
- Always use whole number years (integers), no decimals
- Example: Years shown: 1998-2024 (not 1998.0-2024.5)
- When plotting time-based data, round years to whole numbers on axes

**Template**:
```
"[WHAT SHOWN]. Data from [SOURCE DESCRIPTION]. [METHOD]. [FILTERING]. 
Coverage: [N MODELS]."
```

**Complete Example**:
```
"Total model records per database by year of creation. Data from model inventory 
and metadata records. Using creation metadata for curated BioModels only (n=1,096), 
publication year for JWS Online (n=675), source-view file date for CellML (n=1,451), 
and modification date for VCell (n=214). Records without a usable date were excluded 
from counts. Years shown: 1998-2024."
```

**Example with Algorithm**:
```
"Average model structure growth over time with linear least-squares regression 
and 95% confidence interval band. Data from model structure statistics. BioModels 
curated only (n=1,096 total). Years shown: 2000-2024."
```

### 5. Standard Save Format

```python
# High quality PNG
fig.savefig(output_path, dpi=180, bbox_inches='tight')
plt.close()  # Important: prevent memory leak
```

**Location**: `/data/figures/`

## Common Patterns

### Stacked Bar Chart
```python
import matplotlib.pyplot as plt
from global_properties import database_color

fig, ax = plt.subplots(figsize=(12, 6))
bottom = np.zeros(len(years))

for database in ["BMDB", "JWS", "CellML", "VCDB"]:
    values = [annual_counts[database].get(y, 0) for y in years]
    ax.bar(years, values, color=database_color(database), bottom=bottom)
    bottom += values

ax.set_xlabel("Year", fontsize=12)
ax.set_ylabel("Model Count", fontsize=12)
fig.suptitle("Models by Year (All Databases)", fontsize=14, fontweight='bold')
```

### Light Colors (Not Annotated)
```python
# Primary: annotated models
ax.bar(years, annotated, color=database_color("BMDB curated"))

# Light: not annotated
ax.bar(years, unannotated, color=database_color("BMDB curated", light=True))
```

### Legend with Database Colors
```python
from matplotlib.patches import Patch

legend_elements = [
    Patch(facecolor=database_color("BMDB curated"), label="BioModels curated"),
    Patch(facecolor=database_color("JWS"), label="JWS Online"),
    Patch(facecolor=database_color("CellML (Physiome)"), label="CellML"),
    Patch(facecolor=database_color("VCell"), label="VCell"),
]
ax.legend(handles=legend_elements, loc='best')
```

## Quality Checklist

Before saving ANY figure, verify:

- [ ] **Title is descriptive** - States what, includes subsetting/modifications
- [ ] **Data validated** - All CSV files readable, expected rows exist
- [ ] **Colors correct** - Uses `database_color()`, no hardcoded hex values
- [ ] **Caption complete** - Includes source, method, filtering, coverage
- [ ] **DPI = 180** - High quality for printing/publication
- [ ] **Fonts readable** - Title 14pt, labels 11-12pt, text 10pt
- [ ] **Legend present** - For multi-category figures
- [ ] **Layout tight** - `bbox_inches='tight'` used in savefig()
- [ ] **plt.close() called** - After savefig() to free memory
- [ ] **Filename correct** - Follows naming convention with descriptive parts
- [ ] **Saved to /data/figures/** - Correct location
- [ ] **No hardcoded colors** - All database colors use `database_color()` function
- [ ] **Reproducible** - Script documents all data sources and transformations
- [ ] **Script structured** - Follows template with docstring, functions, error handling
- [ ] **Data validation included** - Script checks data integrity before plotting

## Script Template

```python
#!/usr/bin/env python3
"""Generate Figure F#: [Short description of what figure shows]."""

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

from global_properties import database_color, NEUTRAL_COLOR

OUTPUT = ROOT / "data/figures/level1_figure_f#_description.png"


def read_csv(path: Path) -> list[dict[str, str]]:
    """Load CSV file with proper encoding."""
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def validate_data(data: list[dict], required_fields: list[str]) -> None:
    """Ensure data quality before plotting."""
    if not data:
        raise ValueError("Data is empty")
    
    sample = data[0]
    for field in required_fields:
        if field not in sample:
            raise ValueError(f"Missing required field: {field}")
    
    print(f"✓ Validated {len(data)} records with fields: {', '.join(required_fields)}")


def load_data() -> dict:
    """Load and validate all required data."""
    inventory = read_csv(ROOT / "data/detailed_curated/model_inventory.csv")
    validate_data(inventory, ["Model", "Directly annotated elements"])
    return {"inventory": inventory}


def create_figure(data: dict) -> None:
    """Create and save figure with title, legend, and caption."""
    inventory = data["inventory"]
    
    # Prepare data for plotting
    # ...
    
    # Create figure
    fig = plt.figure(figsize=(12, 8))
    ax = fig.add_subplot(111)
    
    # Add plot
    ax.bar(x_data, y_data, color=database_color("BMDB curated"))
    
    # Title
    fig.suptitle("Descriptive Title (1998-2024)", fontsize=14, fontweight='bold')
    
    # Legend (if needed)
    legend_elements = [
        Patch(facecolor=database_color("BMDB curated"), label="BioModels curated"),
        Patch(facecolor=database_color("JWS"), label="JWS Online"),
    ]
    ax.legend(handles=legend_elements, loc='best')
    
    # Caption
    caption = (
        "What this shows. Data from model inventory and metadata records. "
        "Method: [how data was collected/algorithm used if applicable]. "
        "Filtering: [what excluded]. "
        f"Coverage: {len(inventory)} total models assessed. Years shown: 2000-2024."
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

## Color Reference

| Database | Primary | Light | Key |
|----------|---------|-------|-----|
| BioModels (BMDB) | #0072B2 (Blue) | #A5CEE4 | "BMDB" / "BMDB curated" |
| CellML | #009E73 (Green) | #A5DFD0 | "CellML" / "CellML (Physiome)" |
| JWS Online | #CC79A7 (Magenta) | #EBD0E2 | "JWS" |
| VCell | #D55E00 (Orange) | #F0BFA5 | "VCDB" / "VCell" |
| Neutral/Other | #7C7B7B (Gray) | — | NEUTRAL_COLOR |

## Data Sources Reference

| Data Type | File | Key Field |
|-----------|------|-----------|
| Model counts by year | `/data/level1/year_distributions.csv` | models, year, database |
| Model metadata | `/data/level2/model_metadata_by_model.csv` | model_id, database, publication_year |
| Model inventory | `/data/detailed_*/model_inventory.csv` | Model, Download status |
| Structure counts | `/data/detailed_*/model_structure_counts.csv` | Compartments, Species, Reactions |
| Element coverage | `/data/detailed_*/model_structure_counts.csv` | Directly annotated elements |

## Outlier Handling

**Standard threshold**: Any count > 500 (species/reactions/compartments)

**When removing outliers**:
1. Apply filter: `v <= threshold`
2. Count excluded: `excluded = total - len(filtered)`
3. Add to title: "Outliers Removed"
4. Add to caption: "Models with [field] >500 excluded: [n] models removed"
5. Use filename: `_without_outliers`

**Example**:
```python
threshold = 500
excluded_count = sum(1 for v in values if v > threshold)
filtered_values = [v for v in values if v <= threshold]
# Title: "Species Distribution - Outliers Removed"
# Caption: f"Species count >500 excluded: {excluded_count} models removed"
```

## Advanced Usage

### Multiple Figure Variants
Create variants for the same data with different subsetting:
- Original: `level1_figure_f4_average_structures.png`
- Without outliers: `level1_figure_f4b_average_structures_without_outliers.png`
- BioModels only: `level1_figure_f4a_average_structures_biomodels_curated.png`

Each variant gets its own descriptive filename and updated caption explaining the filtering.

### Database-Specific Variants
When showing same data for different databases:
- Pooled: `level1_figure_f3b_average_structures_by_publication_year_pooled_total.png`
- BioModels: `level1_figure_f3b_average_structures_by_publication_year_biomodels_curated.png`
- JWS: `level1_figure_f3b_average_structures_by_publication_year_jws.png`
- VCell: `level1_figure_f3b_average_structures_by_publication_year_vcell.png`

## Common Issues & Solutions

**Issue**: Figure colors don't match other figures
- **Solution**: Use `database_color()` function - never hardcode hex values

**Issue**: Title doesn't explain what's shown
- **Solution**: Add descriptive elements (date range, database name, subsetting, modifications)

**Issue**: Caption doesn't explain data source
- **Solution**: Include specific CSV file paths in caption

**Issue**: Outliers removed but title doesn't say so
- **Solution**: Add "Outliers Removed" to title, explain in caption

**Issue**: Figure doesn't match naming convention
- **Solution**: Rename to `level1_figure_f#_description[_modification].png`

## Related Documentation

- **[global_properties.py](../global_properties.py)** - Database colors and aliases
- **[naming_conventions.SKILL.md](naming_conventions.SKILL.md)** - File naming standards

## Examples from Existing Figures

**F1: Models by Annotation** - Stacked bar chart showing models with/without annotations
- Uses light colors for "not annotated" category
- Database colors from global_properties
- Multi-database comparison

**F2: Models by Year** - Time series showing annual model counts
- Multiple variants (stacked, grouped, with/without JWS)
- Shows same data visualized different ways
- Year range in title

**F3: Average Structures by Year** - Publication year trends
- Multiple variants by database
- Demonstrates outlier handling
- Shows different date sources by database

**F4: Average Structures** - Overall structure statistics
- Variants with/without outliers
- Box plot or bar chart by database

**F5: Annotation Completeness** - Complex multi-panel figure
- Stacked coverage showing assessed/unannotated/unknown states

**F6-F7: Species Distribution** - Histogram
- F6: With outliers included
- F7: Outliers removed (3 models excluded)
- Compare to see effect of filtering

## Quick Start

1. **New figure?** → Review this skill (10 min)
2. **Need code?** → Copy script template above, adapt to your data
3. **Need colors?** → Use `database_color()` function from global_properties
4. **Captions** → Use human-readable data descriptions, full algorithm names, whole-number years
5. **Need help?** → See Common Patterns or complete examples in this skill
6. **Before saving?** → Run through Quality Checklist above

---

**Skill Type**: Figure creation and documentation  
**Status**: Active - Use for all new and updated figures  
**Last Updated**: 2026-12-08  
**Integration**: Works with global_properties.py for colors and data files in /data/
