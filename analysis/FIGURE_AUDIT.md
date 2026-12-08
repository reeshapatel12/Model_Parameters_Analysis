# Figure Creation Audit

## Status of Existing Figures

This document audits existing figures against the new FIGURE_CREATION_SKILL.md standards.

### Figures Requiring Updates

#### High Priority (Missing Critical Elements)

1. **F3b variants** (`level1_figure_f3b_average_structures_by_publication_year*.png`)
   - **Status**: ⚠️ Needs caption and title review
   - **Issue**: Unclear which database(s) included in "publication_year" variants
   - **Action**: Update titles to show "(Publication Year Based)" and include source clarification
   - **Files affected**: 
     - `level1_figure_f3b_average_structures_by_publication_year.png`
     - `level1_figure_f3b_average_structures_by_publication_year_biomodels_curated.png`
     - `level1_figure_f3b_average_structures_by_publication_year_jws.png`
     - `level1_figure_f3b_average_structures_by_publication_year_vcell.png`
     - `level1_figure_f3b_average_structures_by_publication_year_pooled_total.png`

2. **F6-F7 Species Distribution**
   - **Status**: ⚠️ Titles may not clearly indicate outlier removal status
   - **Files**: 
     - `level1_figure_f6_curated_biomodels_species_distribution.png`
     - `level1_figure_f7_curated_biomodels_species_distribution_without_outliers.png`
   - **Action**: Verify F6 title doesn't claim outliers included if they're not, or rename to clarify
   - **Check**: Compare F6 and F7 side-by-side to verify filtering difference

3. **Year-restricted variants** (e.g., `level1_figure_f2_models_by_year_grouped_since_2000.png`)
   - **Status**: ⚠️ Title may not indicate year restriction
   - **Action**: Update title to show "(Since 2000)" or similar

#### Medium Priority (Could Use Enhancement)

4. **Figures without clear database indication**
   - **Files affected**:
     - `level1_figure_f2_models_by_year_grouped.png` - Verify all 4 databases included
     - `model_distribution_by_year_without_jws.png` - Non-standard naming, rename to level1 convention
     - `annotation_counts_by_year_without_jws.png` - Non-standard naming, rename

5. **Legacy naming patterns**
   - **Issue**: Some figures don't follow `level1_figure_f#` convention
   - **Files affected**:
     - `model_distribution_by_year_without_jws.png` → Should be `level1_figure_fX_model_counts_without_jws.png`
     - `annotation_counts_by_year_without_jws.png` → Should be `level1_figure_fX_annotation_counts_without_jws.png`
     - `annotation_percentage_by_year_without_jws.png` → Should be `level1_figure_fX_annotation_percentage_without_jws.png`

#### Low Priority (Already Compliant or Minor Issues)

6. **F1: Models by Annotation**
   - **Status**: ✅ Good naming, likely has proper colors
   - **Action**: Verify caption includes coverage numbers

7. **F2: Models by Year** (main version)
   - **Status**: ✅ Good naming
   - **Action**: Verify caption explains year source differences by database

8. **F4: Average Structures**
   - **Status**: ✅ Good naming
   - **Action**: Verify caption addresses outlier handling

9. **F5: Completeness**
   - **Status**: ✅ Complex multi-panel, check that caption explains all panels

## Recommended Update Actions

### Phase 1: Immediate (Critical Clarity Issues)

**Action 1**: Update F3b figure titles
- Clarify that "publication_year" variants use publication year (not creation date)
- Distinguish which figures are BioModels-only vs multi-database
- Update file names if needed for clarity

**Action 2**: Update F6-F7 titles
- Ensure F6 clearly shows outliers ARE included
- Ensure F7 clearly shows outliers ARE removed
- If titles unclear, rename files to include `_with_outliers` / `_without_outliers`

**Action 3**: Update year-restricted figure titles
- Add date range to title (e.g., "Since 2000" or "1998-2024")

### Phase 2: Standardization (Naming Convention)

**Action 4**: Rename legacy figures
- `model_distribution_by_year_without_jws.png` → `level1_figure_f2a_model_counts_by_year_without_jws.png`
- `annotation_counts_by_year_without_jws.png` → `level1_figure_f1a_annotation_counts_by_year_without_jws.png`
- `annotation_percentage_by_year_without_jws.png` → `level1_figure_f1b_annotation_percentage_by_year_without_jws.png`

### Phase 3: Validation (All Figures)

**Action 5**: Audit all figure captions
- Verify data source files are listed
- Verify filtering/exclusions are explained
- Verify model coverage numbers are included
- Add if missing

**Action 6**: Verify color usage
- Spot-check figures use `database_color()` colors
- Verify light colors used for "not annotated" categories
- Ensure consistency across all figures

## Implementation Steps

### Step 1: Review Existing Scripts
- Find script that generated each figure (usually in `analysis/plot_*.py`)
- Review script to understand data source and transformations
- Document findings

### Step 2: Update Scripts
- Add/improve titles with descriptive information
- Enhance captions with all required information
- Verify color usage
- Add data validation

### Step 3: Regenerate Figures
- Run updated scripts
- Compare new figures with old to ensure visual consistency
- Verify file sizes reasonable (should be similar to previous version)

### Step 4: Document Changes
- Create changelog of which figures were updated and why
- Link to specific commits/PRs

## Notes for Future Figures

When creating new figures:
1. ✅ Use this skill guide BEFORE writing code
2. ✅ Plan title, caption, colors FIRST
3. ✅ Implement figure following template
4. ✅ Validate all data before plotting
5. ✅ Test colors are correct
6. ✅ Review caption completeness
7. ✅ Use correct filename convention
8. ✅ Save to /data/figures/ with DPI=180

## Tracking

- [ ] F1 - Audit complete
- [ ] F2 (all variants) - Audit complete
- [ ] F3 (all variants) - Audit complete
- [ ] F4 (all variants) - Audit complete
- [ ] F5 - Audit complete
- [ ] F6 - Audit complete
- [ ] F7 - Audit complete
- [ ] Legacy figures - Renamed and re-generated
- [ ] All captions - Verified complete
- [ ] All colors - Verified correct
- [ ] All scripts - Updated to follow skill guide

---

**Last Updated**: 2026-12-07  
**Status**: Ready for implementation  
**Next Step**: Execute Phase 1 updates to fix critical clarity issues
