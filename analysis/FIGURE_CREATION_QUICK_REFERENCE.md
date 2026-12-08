# Figure Creation - Quick Reference

## One-Page Summary

### File Naming
```
level1_figure_f<#>_<description>[_<modification>].png
```
Examples:
- `level1_figure_f2_models_by_year_grouped.png`
- `level1_figure_f4b_average_structures_without_bmdb_species_outliers.png`

### Title (Always Include)
```python
fig.suptitle("Models by Year (1998-2024, BioModels Curated Only)", 
             fontsize=14, fontweight='bold')
```
✅ What it shows  
✅ Date range or subsetting  
✅ Outliers removed (if applicable)  

### Colors (Never Hardcode)
```python
from global_properties import database_color, NEUTRAL_COLOR

color = database_color("BMDB curated")  # #0072B2
light = database_color("JWS", light=True)  # #EBD0E2
neutral = NEUTRAL_COLOR  # #7C7B7B
```

| Database | Primary | Light | Key |
|----------|---------|-------|-----|
| BMDB | #0072B2 | #A5CEE4 | "BMDB" / "BMDB curated" |
| CellML | #009E73 | #A5DFD0 | "CellML" / "CellML (Physiome)" |
| JWS | #CC79A7 | #EBD0E2 | "JWS" |
| VCell | #D55E00 | #F0BFA5 | "VCDB" / "VCell" |

### Caption Template
```python
caption = (
    "[WHAT SHOWN]. "
    "Data from [SOURCE CSV]. "
    "[COLLECTION METHOD]. "
    "[FILTERING/EXCLUSIONS]. "
    "Coverage: [N MODELS]."
)
fig.text(0.5, -0.10, caption, ha='center', fontsize=10, wrap=True)
```

**Example**:
```
"Total model records per database by year. Data from /data/detailed_curated/model_inventory.csv 
and /data/level2/model_metadata_by_model.csv. Using dcterms:created for BioModels curated 
only (n=1,096), publication year for JWS (n=675). CellML and VCell with available metadata. 
Records without usable date excluded."
```

### Save Figure
```python
fig.savefig(output_path, dpi=180, bbox_inches='tight')
plt.close()
```

## Checklist Before Saving

- [ ] **Title descriptive** - Shows what, includes subsetting/outliers
- [ ] **Data valid** - All files readable, expected rows exist
- [ ] **Colors correct** - Uses `database_color()`, no hardcoding
- [ ] **Caption complete** - Source file, method, filtering, coverage
- [ ] **DPI=180** - High quality
- [ ] **Fonts readable** - Title 14pt, labels 11-12pt, text 10pt
- [ ] **Legend present** - For multi-category figures
- [ ] **tight layout** - `bbox_inches='tight'`
- [ ] **plt.close()** - Called after savefig
- [ ] **Filename correct** - Descriptive, follows naming convention
- [ ] **Saved to /data/figures/** - Correct location

## Common Patterns

### Stacked Bar (by Database)
```python
for database in ["BMDB", "JWS", "CellML", "VCDB"]:
    ax.bar(years, values, color=database_color(database), bottom=bottom)
```

### Grouped Bar (by Database)
```python
for i, database in enumerate(["BMDB", "JWS", "CellML", "VCDB"]):
    ax.bar(x + i*width, values, width, color=database_color(database))
```

### Light Color (Not Annotated)
```python
ax.bar(years, unannotated, color=database_color(database, light=True))
```

### Legend with Patches
```python
from matplotlib.patches import Patch
legend_elements = [
    Patch(facecolor=database_color("BMDB curated"), label="BioModels curated"),
    Patch(facecolor=database_color("JWS"), label="JWS Online"),
]
ax.legend(handles=legend_elements, loc='best')
```

## Data Sources Reference

| Data | Source File | Key Field |
|------|-------------|-----------|
| Model counts | `/data/level1/year_distributions.csv` | models, year, database |
| Metadata | `/data/level2/model_metadata_by_model.csv` | model_id, database, publication_year |
| Inventory | `/data/detailed_*/model_inventory.csv` | Model, Download status, Created date |
| Structure counts | `/data/detailed_*/model_structure_counts.csv` | Model, Compartments, Species, Reactions |
| Element coverage | `/data/detailed_*/model_structure_counts.csv` | Directly annotated elements |
| Publication year | `/data/level2/model_metadata_by_model.csv` | publication_year |

## Outlier Handling

**Common Threshold**:
- Species/Reactions/Compartments count > 500 → outlier

**When Removing Outliers**:
1. Apply filter: `v <= threshold`
2. Count excluded: `excluded = total - len(filtered)`
3. Add to title: `"- Outliers Removed"`
4. Add to caption: `"Models with [field] >[threshold] excluded: [n] models removed"`
5. Use filename: `_without_outliers` or `_outliers_removed`

**Example**:
```python
threshold = 500
outliers = sum(1 for v in values if v > threshold)
filtered = [v for v in values if v <= threshold]
# Title: "Species Distribution - Outliers Removed"
# Caption: "Species count >500 excluded: 3 models removed"
```

## Recent Figures Summary

| Figure | Shows | Key Pattern | Variants |
|--------|-------|------------|----------|
| F1 | Models by annotation | Stacked bars | — |
| F2 | Models by year | Time series | stacked, grouped, ±JWS |
| F3 | Avg structures by year | Trends | by DB, pooled, ±outliers |
| F4 | Avg structures overall | Distribution | ±outliers |
| F5 | Annotation/unit coverage | Stacked coverage | Multi-panel |
| F6-F7 | Species distribution | Histogram | ±outliers |

## Full Skill Guide

👉 See `FIGURE_CREATION_SKILL.md` for complete documentation

---

**Use this skill for**: ALL new figures AND when updating old ones
