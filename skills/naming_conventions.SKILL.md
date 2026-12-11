# Skill: Naming Conventions for Files, Folders, and Resources

## Overview

This skill documents naming conventions for all new files, folders, and resources in the Model Parameters Analysis project. These conventions ensure consistency, clarity, and maintainability across the codebase.

**Note**: These conventions apply only to NEW files created going forward. Existing files retain their current naming.

## When to Use

- Creating new Python scripts
- Adding data files (CSV, JSON, etc.)
- Creating new analysis outputs
- Naming new folders or modules
- Generating new figures
- Creating documentation

---

## File and Folder Naming

### Python Scripts

**Convention**: `snake_case.py`

**Rules**:
- Use lowercase letters, numbers, and underscores only
- Separate words with underscores
- Be descriptive and action-oriented when possible

**Examples**:
```
extract_params.py
normalize_params.py
analyze_units.py
test_extract_curated_structure_counts.py
fetch_biomodels_catalog.py
```

**Purpose-Based Prefixes** (optional, for clarity):
- `extract_*` — Scripts that harvest and extract data from sources
- `analyze_*` — Scripts that analyze or summarize extracted data
- `test_*` — Unit tests for other scripts
- `fetch_*` — Scripts that download data from online sources
- `normalize_*` — Scripts that standardize/normalize data
- `process_*` — Scripts that transform or clean data
- `export_*` — Scripts that write workbooks or export formats

### Data Files

**CSV Files**

**Convention**: `snake_case.csv`

**Rules**:
- Descriptive names indicating content
- Include scope (e.g., database name, data type, processing stage)
- Include `_raw` for unprocessed data, `_processed` or `_normalized` for cleaned data

**Examples**:
```
parameters.csv                                    # Raw parameters
parameters_normalized.csv                         # Normalized/standardized
annotated_elements.csv                            # Extracted annotations
species_raw.csv                                   # Raw species data
species_processed.csv                             # Cleaned species data
complete_element_inventory.csv                    # Comprehensive inventory
model_references.csv                              # Model reference data
curated_biomodel_annotations.csv                  # Model-level annotations
species_annotation_statistics.csv                 # Summary statistics
```

**JSON Files**

**Convention**: `snake_case.json`

**Rules**:
- Use descriptive names
- Include purpose (e.g., `config`, `defaults`, `summary`)

**Examples**:
```
default_units.json                                # Default unit mappings
unit_summary.json                                 # Unit statistics summary
database_counts.csv                               # Inventory counts
year_distributions.csv                            # Year-based aggregations
```

### Notebooks

**Convention**: `snake_case.ipynb`

**Rules**:
- Descriptive name indicating purpose or analysis type
- Use level prefixes if part of a structured workflow

**Examples**:
```
level1_figures.ipynb                              # Level 1 figure generation
level1_level2_data_visualizations.ipynb           # Multi-level data viz
annotation_analysis.ipynb                         # Annotation-focused analysis
```

### Figures/Images

**Convention**: `level<N>_figure_f<number>_<description>[_<modification>].png`

**Rules**:
- Always start with `level` prefix indicating analysis level
- Use `figure_f<number>` where `<number>` is the figure identifier
- Include concise, lowercase description
- Add optional `_<modification>` suffix if data is altered (e.g., `_outliers_removed`, `_without_jws`, `_grouped`)
- Use underscores to separate components
- End with `.png` extension

**Examples**:
```
level1_figure_f1_models_by_annotation.png
level1_figure_f2_models_by_year_grouped.png
level1_figure_f2a_models_by_year_without_jws.png
level1_figure_f3_average_structures_by_year_biomodels_curated.png
level1_figure_f4b_average_structures_without_outliers.png
level1_figure_f6_curated_biomodels_species_distribution.png
level1_figure_f7_curated_biomodels_species_distribution_outliers_removed.png
level1_figure_f10_biomodels_curated_model_size_smooth_growth_outliers_removed.png
```

**Figure Naming Modifiers**:
```
_outliers_removed     # When outlier filtering is applied
_without_outliers     # Alternative phrasing
_grouped              # When data is grouped (by database, year, etc.)
_since_<year>         # When time-filtered (e.g., _since_2000)
_<database>           # When database-specific (e.g., _jws, _biomodels_curated)
_<subset>             # Other subsets (e.g., _pooled_total, _publication_year)
```

### Documentation Files

**Convention**: `snake_case.md` for general docs; `<name>.SKILL.md` for skill files

**Rules**:
- Use `snake_case.md` for README and documentation
- Use `<name>.SKILL.md` for skill files in the `skills/` directory
- Skill files should use descriptive names reflecting their purpose

**Examples**:
```
README.md
ANALYSIS_SUMMARY.md
CROSS_DATABASE_MATCHING_README.md
START_HERE.md

# Skill files (in skills/ directory)
figure_creation.SKILL.md
naming_conventions.SKILL.md
similar_models.SKILL.md
```

---

## Folder Structure

**Convention**: `snake_case/` for folders

**Rules**:
- Use lowercase letters, numbers, and underscores
- Separate words with underscores
- Group related scripts by their purpose or database

**Standard Folders**:
```
curated_biomodels/              # BioModels curated scripts
  annotations/                  # Annotation extraction/analysis
  species/                       # Species-level analysis
  detailed/                      # Detailed curation extraction

uncurated_biomodels/            # BioModels uncurated scripts

cellml_models/                  # CellML/Physiome scripts
  detailed/                      # Detailed extraction

vcell_models/                   # VCell scripts
  detailed/                      # Detailed extraction

jws_models/                     # JWS Online scripts

level1_database_overview/       # Level 1 analysis (database summaries)

level2_model_metadata/          # Level 2 analysis (model metadata)

unit_normalization/             # Unit standardization

data/                           # All data outputs
  curated/                      # BioModels curated data
    raw/                        # Raw extracted data
    processed/                  # Cleaned/normalized data
    statistics/                 # Summary statistics
    annotations/                # Annotation data
    config/                     # Configuration files (default_units.json)
  
  detailed_curated/             # Detailed curated BioModels
  detailed_cellml/              # Detailed CellML
  detailed_vcell/               # Detailed VCell
  
  jws/                          # JWS Online data
  vcell/                        # VCell data
  cellml/                       # CellML data (Physiome)
  
  figures/                      # Generated figures
  analysis/                     # Cross-database analysis
    publication_overlap/        # Publication matching results
  
  level1/                       # Level 1 outputs
  level2/                       # Level 2 outputs

analysis/                       # Jupyter notebooks for analysis

skills/                         # Skill documentation files
```

---

## Variable and Constant Naming (Python)

**Convention**: `UPPER_SNAKE_CASE` for constants; `lower_snake_case` for variables and functions

**Rules**:
- Module-level constants: `UPPER_SNAKE_CASE`
- Variables, functions, parameters: `lower_snake_case`
- Private/internal: prefix with underscore (`_private_var`)

**Examples**:
```python
# Constants
DATABASE_COLORS = {...}
DATABASE_ALIASES = {...}
DATABASE_LIGHT_COLORS = {...}
NEUTRAL_COLOR = "#7C7B7B"

# Functions
def database_color(database: str, *, light: bool = False) -> str:
    pass

def extract_params(input_file: str) -> pd.DataFrame:
    pass

# Variables
model_id = "BIOMD0000000001"
parameter_values = [1.0, 2.5, 3.1]
```

---

## Class Naming (Python)

**Convention**: `PascalCase` for class names

**Rules**:
- Use PascalCase (capitalize each word)
- Be descriptive of the entity the class represents
- Avoid abbreviations unless widely understood

**Examples**:
```python
class BioModelsExtractor:
    pass

class DetailedCuratedAnalyzer:
    pass

class PublicationMatcher:
    pass
```

---

## Database Identifiers and Abbreviations

**Convention**: Use standardized abbreviations

**Standard Database Names**:
```
BMDB          # BioModels (all origins)
BMDB curated  # Curated BioModels only
BMDB uncurated  # Uncurated BioModels
BMDB autogenerated  # Automatically generated BioModels
CellML        # CellML models (Physiome)
JWS           # JWS Online
VCDB          # VCell Database
```

**Aliases** (defined in `global_properties.py`):
```python
DATABASE_ALIASES = {
    "BMDB curated": "BMDB",
    "BMDB uncurated": "BMDB",
    "BMDB autogenerated": "BMDB",
    "BMDB (all origins)": "BMDB",
    "Curated BioModels": "BMDB",
    "CellML (Physiome)": "CellML",
    "VCDB (VCell)": "VCDB",
    "VCell": "VCDB",
}
```

---

## Record Types and Data Categories

**Convention**: Use descriptive, lowercase identifiers with underscores

**Common Record Types**:
```
parameter              # Global kinetic/model parameter
compartment_size       # Compartment/volume size
species_initial        # Species initial amount/concentration
time_unit              # Model time unit
kinetic_formula        # Reaction kinetics formula
```

**Common Field Names**:
```
model_id               # Unique model identifier
model_name             # Human-readable model name
database               # Source database (BMDB, CellML, JWS, VCDB)
organism               # Organism/species
authors                # Author list
publication_id         # DOI, PMID, or other publication identifier
publication_title      # Publication title
year                   # Year (created, submitted, or published)
cell_type              # Cell type context
tissue                 # Tissue context
disease                # Disease context
pathway                # Biological pathway
modeling_approach      # Approach (ODE, PDE, stochastic, etc.)
model_type             # Type classification
format                 # File format (SBML, CellML, etc.)
```

---

## Configuration Files

**Convention**: Follow language conventions with descriptive names

**Python Config Modules**:
```
*_config.py           # Module-level configuration
  Example: jws_config.py, detailed_config.py
```

**JSON Config Files**:
```
<entity>_config.json  # Configuration in JSON format
default_units.json    # Default unit mappings
```

---

## Test Files

**Convention**: `test_*.py` for unit tests

**Rules**:
- Prefix with `test_`
- Match the name of the module being tested
- Keep in the same directory or in a dedicated `tests/` folder

**Examples**:
```
test_extract_curated_structure_counts.py    # Tests for extract_curated_structure_counts.py
test_normalize_params.py                     # Tests for normalize_params.py
```

---

## Skill Files

**Convention**: `<name>.SKILL.md` in the `skills/` directory

**Rules**:
- Always stored in the `skills/` folder
- Use `.SKILL.md` extension (uppercase)
- Descriptive name before `.SKILL.md`
- Use `snake_case` for the name part

**Examples**:
```
skills/figure_creation.SKILL.md
skills/naming_conventions.SKILL.md
skills/model_matching.SKILL.md
```

**Skill File Structure**:
- Title: `# Skill: <Descriptive Name>`
- Overview section
- Purpose section
- When to Use section
- Key Components/Guidelines
- Examples

---

## Cross-Database Analysis Outputs

**Convention**: Include scope and context in filenames

**Examples**:
```
model_identity_review.csv                    # Cross-database model pair evidence
model_identity_decisions.csv                 # Human-maintained decisions
publication_overlap_summary.csv              # Publication matching summary
CROSS_DATABASE_MATCHING_README.md            # Documentation
```

---

## Summary Checklist for New Files

When creating a new file, ask:

- [ ] Is it a Python script? → Use `snake_case.py` with descriptive name
- [ ] Is it data output? → Use `snake_case.csv` or `.json` with scope
- [ ] Is it a figure? → Use `level<N>_figure_f<number>_<description>.png`
- [ ] Is it documentation? → Use `snake_case.md` or `<name>.SKILL.md`
- [ ] Is it a folder? → Use `snake_case/` naming
- [ ] Does it belong in `skills/`? → Ensure it's `<name>.SKILL.md`
- [ ] Is it a test? → Use `test_*.py` naming
- [ ] Is it configuration? → Use `*_config.py` or `.json` naming
- [ ] Does it relate to a specific database? → Consider adding database abbreviation
- [ ] Is there existing code doing similar work? → Follow its naming pattern

---

## References

- Python style guide: [PEP 8](https://www.python.org/dev/peps/pep-0008/)
- Project structure: [README.md](../README.md)
- Global properties: [global_properties.py](../global_properties.py)
- Figure creation skill: [figure_creation.SKILL.md](figure_creation.SKILL.md)
