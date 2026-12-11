# Skill: References and Data Sources

## Overview

This skill maintains a manuscript-ready bibliography for the Model Parameters Analysis project in `references.md` at the repository root. The bibliography credits the research, data, methods, and software that support the project and can serve as the References section at the end of a manuscript.

## Purpose

- **Transparency**: Track the origin of all data sources and methods
- **Reproducibility**: Enable readers to find and verify source data
- **Attribution**: Properly credit authors, databases, and tools
- **Traceability**: Link analysis to original research and databases

## When to Use

- Building or refreshing the project bibliography or preparing a manuscript
- Creating or updating documentation that references external sources
- Citing data sources in figure captions or analysis notebooks
- Describing methods used in analysis
- Referencing algorithms or statistical approaches
- Recording software versions or dependencies

---

## Repository-wide Bibliography Workflow

1. **Inventory and inspect the entire repository.** Start at the repository root and enumerate project files across all directories, including hidden project configuration and current untracked project files. Review documentation, source code and comments, notebooks and outputs, dependency manifests, data tables and metadata, model files, and generated reports. Use format-aware extraction for structured or binary files where available. Exclude version-control internals, installed dependencies, caches, and credentials. Report any project files or formats you could not inspect.
2. **Collect sources and record their context.** Search for formal citations, DOIs, PubMed IDs, URLs, and named databases, datasets, standards, methods, and software with missing citations. Include relevant original model papers, research and methods papers, database and dataset publications, specifications, software citations, and official documentation or access pages that support the manuscript. Review identifiers in records for relevance to the study and retain the input paths where each source was found or used. Skip incidental links such as badges and generic navigation.
3. **Verify and deduplicate.** Check bibliographic metadata and links against publishers, DOI records, or official resource pages. Prefer the primary paper and its DOI when available. Cite a paper and a related website separately when they serve distinct purposes, such as crediting the resource and documenting data access. Merge repeated citations by DOI, PMID, canonical URL, or bibliographic identity. Flag unresolved sources in the run summary without inventing missing details.
4. **Write the manuscript reference list.** Create or update `references.md` at the repository root on every application of this skill. Use a `# References` heading and one complete entry per source, alphabetized by first author or organization. Include authors or organization, year when available, title, publication or resource, applicable volume, issue, pages or version, and a DOI link or stable URL. Give access dates for undated or changing web resources. Preserve manually curated entries and useful corrections when merging updates.
5. **Check the result.** Confirm that the bibliography covers the relevant sources found in the review, that its entries are unique and consistently formatted, and that verified links point to the cited works. Summarize additions, corrections, and any gaps or unresolved sources outside the manuscript reference list.

---

## Citation Format

Use **Chicago Manual of Style (Notes and Bibliography)** for the reference list unless a target journal specifies a different style. This format supports:
- Full bibliographic details for verification
- URLs with consistent formatting
- API endpoints and database access information

**Basic Format**:
```
Author Last Name, First Name. "Title of Work." Title of Website/Database. 
Accessed Month Date, Year. URL
```

**Example**:
```
BioModels Database. "BioModels Online." European Bioinformatics Institute. 
Accessed December 2026. https://www.biomodels.org
```

---

## Database and Repository Sources

### BioModels Database

**Citation**: European Bioinformatics Institute. "BioModels." Accessed December 2026. https://www.biomodels.org

**Details**:
- **Full URL**: https://www.biomodels.org
- **API Endpoint**: https://www.biomodels.org/search
- **Model Download**: https://www.biomodels.org/model/download/{model_id}
- **Release Repository**: https://ftp.ebi.ac.uk/pub/databases/biomodels/releases/latest/
- **Identifier Format**: BIOMD followed by 10 digits (e.g., BIOMD0000000001)
- **Curated vs. Uncurated**: Project uses curated models (BIOMD*) which undergo peer review
- **Metadata Fields**: Model name, authors (bibo:authorList), publication ID/DOI, cell type, tissue, disease, pathway
- **Annotation Format**: SBML with RDF annotations; dcterms:created for model creation date, dcterms:creator for authors
- **Data Export**: Complete model SBML files; catalog in both web interface and downloadable archive format

### JWS Online (Stellenbosch University)

**Citation**: Olivier, B. G., J. L. Snoep, and colleagues. "JWS Online Cellular Systems Modelling." Stellenbosch University Department of Biochemistry. Accessed December 2026. https://jjj.biochem.sun.ac.za

**Details**:
- **Primary URL**: https://jjj.biochem.sun.ac.za
- **Alternate Mirror**: https://jjj.mib.ac.uk (UK mirror)
- **Model Catalog**: https://jjj.biochem.sun.ac.za/models/
- **SBML Download**: https://jjj.biochem.sun.ac.za/models/{model_id}/sbml/?download=1
- **Model Format**: SBML with embedded annotations
- **Metadata**: Linked manuscripts with PMID, DOI, publication year
- **Model Creators**: dcterms:creator fields in SBML; fallback to linked manuscript authors
- **Catalog Access**: Web interface with pagination and search
- **REST Manuscript API**: Provides publication metadata, author information, and linked model details

### Physiome Model Repository (CellML)

**Citation**: Hunter, P. J., and colleagues. "Physiome Project Model Repository." University of Auckland. Accessed December 2026. https://models.physiomeproject.org

**Details**:
- **Primary URL**: https://models.physiomeproject.org
- **Model Format**: CellML version 1.0 and 1.1
- **Exposure URLs**: https://models.physiomeproject.org/e/{exposure_id}/view
- **Source-View URL**: https://models.physiomeproject.org/workspace/{workspace_id}
- **Metadata Source**: Model XML files; dc:creator fields indicate original authors
- **Date Fields**: Source-view revision/file dates used (not upload confirmation)
- **Annotation Format**: CellML-specific XML namespaces; RDF annotations in associated metadata

### VCell (Virtual Cell)

**Citation**: Cowan, A. E., and colleagues. "Virtual Cell: A Comprehensive Modeling Framework." University of Connecticut Health Center. Accessed December 2026. https://vcell.org

**Details**:
- **Dev Server API**: https://vcell-dev.cam.uchc.edu/api/v0
- **Model Format**: SBML export from internal VCell format
- **Date Field**: savedDate converted to UTC (proxy for model modification date)
- **Metadata**: Model names, descriptions, associated publications
- **Model Type**: Spatial (PDE) vs. Non-spatial (ODE) determined from SBML structure
- **Spatial Indicators**: Diffusion coefficients, advection coefficients in kinetics
- **Coverage**: Detailed extraction includes model inventory, structure counts, and unit analysis

---

## Annotation and Identifier Standards

### SBML (Systems Biology Markup Language)

**Citation**: Hucka, M., et al. "SBML Level 3 Core Release 2 Specification." SBML.org. Accessed December 2026. http://sbml.org/

**Key Namespaces Used**:
- **Core SBML**: http://www.sbml.org/sbml/level3/version2/core
- **RDF Annotations**: http://www.w3.org/1999/02/22-rdf-syntax-ns#
- **Dublin Core Metadata**: http://purl.org/dc/terms/
- **Dublin Core Elements**: http://purl.org/dc/elements/1.1/
- **Spatial Extension**: http://www.sbml.org/sbml/level3/version1/spatial/version1

### CellML

**Citation**: Cuellar, A. A., et al. "CellML 1.0 and 1.1 Specifications." CellML.org. Accessed December 2026. http://www.cellml.org/

**Key Namespaces**:
- **CellML Core 1.0**: http://www.cellml.org/cellml/1.0#
- **CellML Core 1.1**: http://www.cellml.org/cellml/1.1#
- **CellML Metadata**: http://www.cellml.org/metadata/1.0#
- **BioQuotations (BQS)**: http://www.cellml.org/bqs/1.0#

### Semantic Annotations

**BioModels Ontology Terms**: http://biomodels.net/model-qualifiers/ and http://biomodels.net/biology-qualifiers/

**Identifiers.org Namespace**: https://identifiers.org/ — Provides resolvable URLs for biological identifiers

**Example Resolution**: 
- http://identifiers.org/chebi/C00001 → ChEBI compound
- http://identifiers.org/kegg.compound/C00002 → KEGG compound

---

## Methods and Algorithms

### Statistical Methods

**Symlog Scale (Symmetric Logarithmic Scale)**

Purpose: Display data with both small and large values in the same plot without compression.

Implementation: Matplotlib's `SymLogScale` transformation.

Citation: Matplotlib Development Team. "Matplotlib: Visualization with Python." Matplotlib. Accessed December 2026. https://matplotlib.org/

Usage in Project: Figure F6 and F7 (species distribution) use symlog x-axis to show models with zero species and high-species outliers on the same axis.

---

**Linear Least-Squares Regression with Confidence Intervals**

Purpose: Fit a linear trend to time-series data with uncertainty quantification.

Formula: Ordinary least-squares (OLS) regression: y = mx + b, with 95% confidence intervals derived from residual standard error.

Implementation: scipy.stats.linregress and matplotlib's fill_between for confidence bands.

Citation: Scipy Community. "scipy.stats.linregress Documentation." SciPy. Accessed December 2026. https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.linregress.html

Usage in Project: Figures F9 and F10 (model size growth trends) use linear regression with 95% confidence intervals to show annual average growth in species/reactions counts.

---

**Locally Weighted Scatterplot Smoothing (LOWESS)**

**Note**: This project has moved away from LOWESS in favor of linear least-squares regression for clearer interpretation. LOWESS was explored but replaced with fully described linear regression methods.

For historical reference:

Purpose: Non-parametric smoothing that locally fits weighted regression to subsets of data.

Implementation: statsmodels.nonparametric.lowess.lowess

Citation: Statsmodels Development Team. "LOWESS Smoothing." Statsmodels. Accessed December 2026. https://www.statsmodels.org/

---

**Outlier Detection and Removal**

Purpose: Identify and exclude extreme values to reveal underlying trends.

Threshold Used: Models with >= 1,000 species excluded from distribution and trend figures (Figures F4B, F7, F8, F10).

Rationale: Extreme high-species models are rare (< 2% of curated BioModels) and represent specialized systems (e.g., genome-scale metabolic models); removal clarifies trends in typical mechanistic models.

Citation: N/A (domain-specific threshold defined by project)

---

**String Similarity Matching**

Purpose: Compare model titles and descriptions for potential cross-database duplicates.

Method: Python difflib.SequenceMatcher with ratio() = 2 × matched_characters / total_characters

Thresholds:
- Strong similarity: ratio >= 0.85
- Moderate similarity: ratio >= 0.70
- Weak similarity: ratio >= 0.50

Citation: Python Software Foundation. "difflib — Helpers for computing deltas." Python Standard Library. Accessed December 2026. https://docs.python.org/3/library/difflib.html

Usage in Project: Cross-database model matching scripts use string similarity to identify candidate duplicate records for manual review.

---

### Unit Normalization

**Purpose**: Standardize heterogeneous units across parameters to enable statistical comparison.

**Primary Libraries**:
- Pint (Python Units library): Unit parsing and conversion
- UnitData (custom project module): Project-specific unit hierarchies and conversions

**Citation**: Grecco, H. E. "Pint: Python Units by Example." Pint Documentation. Accessed December 2026. https://pint.readthedocs.io/

**Supported Dimensions**:
- Time: seconds, milliseconds, hours, days, etc.
- Length/Distance: meters, micrometers, nanometers, etc.
- Amount of Substance: moles, millimoles, micromoles, etc.
- Mass: kilograms, grams, milligrams, etc.

**Conversion Status**: Each parameter records conversion success, failure reason, and fallback to default units.

---

## Data Files and File Formats

### CSV Data Tables

All CSV files use UTF-8 encoding with optional BOM and standard RFC 4180 format (comma-separated, quoted fields where needed).

Location: `/data/` directory and subdirectories

Key Tables:
- **Model inventory**: Complete list of models per database with metadata
- **Parameters**: Extracted parameter values, units, and contexts
- **Annotations**: RDF annotations extracted from SBML/CellML
- **Statistics**: Aggregated counts, distributions, and coverage metrics

---

### Excel Workbooks (.xlsx)

Detailed annotation and structure data organized by sheet (following BioModels and JWS workbook conventions).

Sheets:
- Annotated Elements
- Kinetics
- Parameters
- Model References
- Complete Element Inventory
- Annotation Links

---

### JSON Configuration Files

Default units and project configuration in machine-readable format.

Key Files:
- `default_units.json`: Fallback units for each physical dimension
- `extraction_readme.json`: Metadata about extraction run
- `catalog_page_audit.json`: Per-page catalog statistics and failures

---

## External Tools and Libraries

### Python Libraries

**Core Data Processing**:
- pandas: Data manipulation and analysis
- numpy: Numerical computing
- scipy: Scientific computing (statistics, optimization)

**Visualization**:
- matplotlib: Publication-quality plotting
- matplotlib.patches: Drawing geometric shapes and legend elements

**Unit Handling**:
- pint: Python Units library

**Data Serialization**:
- csv: CSV file reading and writing (Python standard library)
- json: JSON parsing and generation (Python standard library)
- openpyxl: Excel workbook manipulation

**Testing**:
- unittest: Python unit testing framework (standard library)

---

## Citation Guidelines for Project Outputs

When citing data or figures from this project:

**Citation Template**:
```
Patel, Reesha. "Model Parameters Analysis Database." GitHub. 
Accessed [Date]. https://github.com/reeshapatel12/Model_Parameters_Analysis
```

**Figure Citation**:
```
Patel, Reesha. "Figure F[#]: [Descriptive Title]." In Model Parameters Analysis 
Database. Accessed [Date]. https://github.com/reeshapatel12/Model_Parameters_Analysis/data/figures/

[Include full caption with data sources, methods, and coverage]
```

**Data File Citation**:
```
Patel, Reesha. "[Data File Name]." Model Parameters Analysis Database. 
Accessed [Date]. https://github.com/reeshapatel12/Model_Parameters_Analysis/data/[path]/
```

---

## Documentation Location

Detailed data source documentation:
- [`data/README.md`](../data/README.md) — Dataset guide with subfolder references
- [`data/level1/README.md`](../data/level1/README.md) — Database counts and year distributions
- [`data/level2/README.md`](../data/level2/README.md) — Model metadata and coverage
- [`data/jws/README.md`](../data/jws/README.md) — JWS extraction details
- [`data/detailed_curated/README.md`](../data/detailed_curated/README.md) — Curated BioModels extraction
- [`jws_models/README.md`](../jws_models/README.md) — JWS pipeline documentation
- [`README.md`](../README.md) — Main project README with extraction workflows

---

## URL References Summary

| Source | URL |
|--------|-----|
| BioModels API | https://www.biomodels.org/search |
| BioModels Model Download | https://www.biomodels.org/model/download/{model_id} |
| BioModels Releases | https://ftp.ebi.ac.uk/pub/databases/biomodels/releases/latest/ |
| JWS Catalog | https://jjj.biochem.sun.ac.za/models/ |
| JWS SBML Download | https://jjj.biochem.sun.ac.za/models/{model_id}/sbml/?download=1 |
| Physiome Repository | https://models.physiomeproject.org |
| Physiome Exposure | https://models.physiomeproject.org/e/{exposure_id}/view |
| VCell API | https://vcell-dev.cam.uchc.edu/api/v0 |
| Identifiers.org | https://identifiers.org/ |
| SBML Specification | http://sbml.org/ |
| CellML Specification | http://www.cellml.org/ |

---

## Best Practices for Referencing Sources

**When Adding New References**:
1. Record the full URL and access date
2. Identify the organization/author maintaining the resource
3. Note the data format (CSV, JSON, API, web interface, etc.)
4. Document any authentication requirements or rate limits
5. Include version numbers for versioned APIs or databases
6. Record any identifier formats or naming conventions used

**When Describing Methods**:
1. Cite the primary paper or official documentation
2. Explain the method in simple language
3. State key parameters or thresholds used
4. Describe why the method was chosen for this project
5. Note any limitations or assumptions

**When Citing Data Sources in Figures**:
1. Use human-readable descriptions (not full file paths)
2. Include the data collection or update date range
3. State the number of records used
4. Explain any filtering or exclusions applied
5. Provide DOI or URL for the data source if available

---

**Skill Type**: Documentation and referencing  
**Status**: Active - Use for all references and citations  
**Last Updated**: 2026-12-11\
**Integration**: Works with figure_creation.SKILL.md and naming_conventions.SKILL.md

---

## Related Skills

- **[figure_creation.SKILL.md](figure_creation.SKILL.md)** — Figure creation with cited data sources
- **[naming_conventions.SKILL.md](naming_conventions.SKILL.md)** — File naming standards
- **[similar_models.SKILL.md](similar_models.SKILL.md)** — Cross-database model matching procedures
