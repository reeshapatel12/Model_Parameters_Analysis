# Figure Creation Skill Guide - Summary

## What Was Created

I've created a comprehensive skill guide system for creating figures in this project. This ensures all figures are consistent, well-documented, and reproducible.

## Files Created (3 files)

### 1. **[FIGURE_CREATION_SKILL.md](analysis/FIGURE_CREATION_SKILL.md)** (16 KB - Main Skill Guide)
Complete reference for all figure creation with:
- **File naming conventions** - `level1_figure_f<#>_<description>[_<modification>].png`
- **Descriptive titles** - What the graph shows, subsetting, outliers removed
- **Color scheme** - Database colors from `global_properties.py` with usage guide
- **Caption requirements** - 5-part structure: what shown, data source, collection method, filtering, coverage
- **Standard properties** - Figure size (12x8 or 14x10), DPI=180, font sizes
- **Data validation** - Pre-figure checks to ensure data integrity
- **Script template** - Standard Python script structure for reproducibility
- **Common patterns** - Stacked bars, grouped bars, distributions
- **Quality checklist** - 15-point verification before saving
- **Related files** - References to data sources and color definitions

### 2. **[FIGURE_CREATION_QUICK_REFERENCE.md](analysis/FIGURE_CREATION_QUICK_REFERENCE.md)** (5 KB - One-Page Summary)
Quick reference card with:
- **Naming template** - Quick example format
- **Title patterns** - What to include
- **Color table** - Quick lookup for all database colors
- **Caption template** - Copy-paste structure with example
- **Before-saving checklist** - 10-point verification
- **Common code patterns** - Ready-to-use code snippets
- **Data sources table** - Quick reference for CSV files
- **Outlier handling** - Standard threshold and documentation approach
- **Figure summary** - Overview of existing 7 main figures

### 3. **[FIGURE_AUDIT.md](analysis/FIGURE_AUDIT.md)** (Audit & Action Plan)
Assessment of existing figures with:
- **Status of 7 main figures** - Current compliance assessment
- **6 figures identified for update** - High/medium/low priority with actions
- **Phase-based remediation plan** - 3 phases for fixing issues
- **Implementation steps** - Detailed procedure for updates
- **Legacy naming issues** - Figures not following standard convention
- **Implementation tracking** - Checklist for all update phases

## Key Requirements Established

### For All New Figures:

1. ✅ **Descriptive Title**
   - What the graph shows (e.g., "Models by Year")
   - Date range or subsetting (e.g., "1998-2024, BioModels Curated Only")
   - Modifications (e.g., "Outliers Removed")

2. ✅ **Proper Colors**
   - Use `database_color("BMDB curated")` - never hardcode hex values
   - Database colors: BMDB (#0072B2), CellML (#009E73), JWS (#CC79A7), VCell (#D55E00)
   - Use light colors for secondary categories (not annotated)

3. ✅ **Complete Caption**
   - What is shown
   - Data source (CSV file paths)
   - Collection method (how years/dates determined)
   - Filtering/exclusions (outliers removed, models subset, etc.)
   - Coverage (how many models analyzed, excluded, retained)

4. ✅ **Proper Save**
   - Location: `/data/figures/`
   - DPI: 180 (high quality)
   - Format: PNG
   - File name: `level1_figure_f#_description.png`
   - Call `plt.close()` after saving

### For Updating Old Figures:

1. ✅ Update title to include subsetting/filtering
2. ✅ Enhance caption with all required information
3. ✅ Verify colors use `database_color()` function
4. ✅ Create new variant if modified (append `_without_outliers` etc.)
5. ✅ Update documentation/captions

## Color Reference Table

| Database | Primary | Light | Key |
|----------|---------|-------|-----|
| BioModels (BMDB) | #0072B2 (Blue) | #A5CEE4 | "BMDB" / "BMDB curated" |
| CellML | #009E73 (Green) | #A5DFD0 | "CellML" / "CellML (Physiome)" |
| JWS Online | #CC79A7 (Magenta) | #EBD0E2 | "JWS" |
| VCell | #D55E00 (Orange) | #F0BFA5 | "VCDB" / "VCell" |

## Sample Caption Template

```
"[WHAT SHOWN]. Data from [SOURCE CSV]. [COLLECTION METHOD]. 
[FILTERING/EXCLUSIONS]. Coverage: [N MODELS]."

Example:
"Total model records per database by year of creation. Data from 
/data/detailed_curated/model_inventory.csv and /data/level2/model_metadata_by_model.csv. 
Using dcterms:created for BioModels curated only (n=1,096), publication year for JWS (n=675). 
Records without usable date excluded. Years shown: 1998-2024."
```

## Existing Figures (7 Main Figures)

| Figure | Shows | Status | Note |
|--------|-------|--------|------|
| F1 | Models by annotation status | ✅ Good | Stacked bars by DB |
| F2 | Models by year (trends) | ⚠️ Some variants need title updates | Multiple variants (stacked, grouped, ±JWS) |
| F3 | Avg structures by year | ⚠️ F3b needs clarity on publication year | Different date sources by DB |
| F4 | Avg structures overall | ✅ Good | ±Outliers variants |
| F5 | Annotation/unit completeness | ✅ Good | Complex multi-panel |
| F6 | Species distribution | ⚠️ Check if outlier handling clear | With outliers included |
| F7 | Species distribution | ⚠️ Check if outlier removal clear | Outliers removed (3 models) |

## Recommended Updates (Prioritized)

### Phase 1 - Critical Clarity Issues (DO FIRST)
- [ ] F3b figures: Add "(Publication Year Based)" to titles
- [ ] F6-F7 figures: Ensure titles clearly show outlier status
- [ ] Year-restricted figures: Show date range in title (e.g., "Since 2000")

### Phase 2 - Naming Standardization
- [ ] Rename legacy figures to follow `level1_figure_f#_` convention:
  - `model_distribution_by_year_without_jws.png` → `level1_figure_f2a_...`
  - `annotation_counts_by_year_without_jws.png` → `level1_figure_f1a_...`
  - `annotation_percentage_by_year_without_jws.png` → `level1_figure_f1b_...`

### Phase 3 - Full Compliance Audit
- [ ] Verify all captions include data source files
- [ ] Verify all captions explain filtering/exclusions
- [ ] Verify all captions include model coverage numbers
- [ ] Verify all scripts use `database_color()` function

## How to Use This Guide

### For Creating NEW Figures:
1. Read [FIGURE_CREATION_QUICK_REFERENCE.md](analysis/FIGURE_CREATION_QUICK_REFERENCE.md) (5 min)
2. Plan your title, caption, and colors FIRST
3. Refer to [FIGURE_CREATION_SKILL.md](analysis/FIGURE_CREATION_SKILL.md) while coding
4. Use provided template structure
5. Run through quality checklist before saving

### For UPDATING Existing Figures:
1. Find the figure in [FIGURE_AUDIT.md](analysis/FIGURE_AUDIT.md)
2. See what needs updating
3. Modify the script following skill guide
4. Regenerate figure
5. Verify visual consistency with original

### For Finding CODE PATTERNS:
1. Check "Common Patterns" in quick reference or main skill guide
2. Copy code snippet
3. Adapt to your data
4. Use provided template structure

## Integration with Existing Code

The skill guide integrates with existing project files:
- **global_properties.py** - Database colors and aliases
- **data/figures/** - Figure output directory
- **analysis/plot_*.py** - Figure creation scripts
- **data/level1/** and **data/level2/** - Data sources

All recommendations respect existing conventions while adding clarity and consistency.

## Next Steps

**Immediate**: Share skill guide with team and reference for all new figures

**Short-term**: Execute Phase 1 updates (title improvements) for existing figures

**Medium-term**: Execute Phase 2 & 3 (naming standardization and full compliance)

**Ongoing**: Use skill guide for all figure creation going forward

---

## Quick Links

- 📖 **Full Skill Guide**: [FIGURE_CREATION_SKILL.md](analysis/FIGURE_CREATION_SKILL.md)
- 📄 **Quick Reference**: [FIGURE_CREATION_QUICK_REFERENCE.md](analysis/FIGURE_CREATION_QUICK_REFERENCE.md)
- 🔍 **Figure Audit**: [FIGURE_AUDIT.md](analysis/FIGURE_AUDIT.md)
- 🎨 **Colors**: See `global_properties.py` for database color definitions
- 📊 **Figures**: All figures in `/data/figures/`

---

**Status**: ✅ Ready to use  
**Created**: 2026-12-07  
**Last Updated**: 2026-12-07
