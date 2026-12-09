"""Reference URLs and citation information for cross-database analysis."""

# Database access URLs
DATABASE_URLS = {
    "BioModels": {
        "base": "https://www.biomodels.org",
        "search": "https://www.biomodels.org/search",
        "model_download": "https://www.biomodels.org/model/download/{model_id}",
        "releases": "https://ftp.ebi.ac.uk/pub/databases/biomodels/releases/latest/",
    },
    "JWS Online": {
        "base": "https://jjj.biochem.sun.ac.za",
        "catalog": "https://jjj.biochem.sun.ac.za/models/",
        "sbml_download": "https://jjj.biochem.sun.ac.za/models/{model_id}/sbml/?download=1",
        "mirror_uk": "https://jjj.mib.ac.uk",
    },
    "Physiome (CellML)": {
        "base": "https://models.physiomeproject.org",
        "exposure": "https://models.physiomeproject.org/e/{exposure_id}/view",
        "workspace": "https://models.physiomeproject.org/workspace/{workspace_id}",
    },
    "VCell": {
        "api": "https://vcell-dev.cam.uchc.edu/api/v0",
        "model": "https://vcell-dev.cam.uchc.edu/api/v0/model/{model_id}",
        "web": "https://vcell.org",
    },
}

# Citation information in Chicago Manual of Style format
CITATIONS = {
    "BioModels": (
        "European Bioinformatics Institute. 'BioModels.' "
        "Accessed December 2026. https://www.biomodels.org"
    ),
    "JWS Online": (
        "Olivier, B. G., J. L. Snoep, and colleagues. "
        "'JWS Online Cellular Systems Modelling.' Stellenbosch University. "
        "Accessed December 2026. https://jjj.biochem.sun.ac.za"
    ),
    "CellML": (
        "Hunter, P. J., and colleagues. "
        "'Physiome Project Model Repository.' University of Auckland. "
        "Accessed December 2026. https://models.physiomeproject.org"
    ),
    "VCell": (
        "Cowan, A. E., and colleagues. "
        "'Virtual Cell: A Comprehensive Modeling Framework.' "
        "University of Connecticut Health Center. "
        "Accessed December 2026. https://vcell.org"
    ),
}

# Method citations
METHOD_CITATIONS = {
    "linear_regression": (
        "Linear least-squares regression with 95% confidence interval "
        "(scipy.stats.linregress)"
    ),
    "symlog_scale": (
        "Symmetric logarithmic scale (Matplotlib SymLogScale) "
        "for display of wide-range data"
    ),
    "string_similarity": (
        "String similarity matching using difflib.SequenceMatcher "
        "with ratio threshold"
    ),
    "outlier_detection": (
        "Outlier detection based on domain-specific threshold "
        "(species count >= 1,000)"
    ),
}
