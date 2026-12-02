"""Paths and schemas for the detailed VCell extraction."""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "data" / "detailed_vcell"
CACHE_DIR = OUTPUT_DIR / "sbml_cache"
WORKBOOK_NAME = "detailed_vcell_model_elements_full.xlsx"

JWS_SCRIPTS = ROOT / "jws_models"
if str(JWS_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(JWS_SCRIPTS))

from jws_config import HEADERS as SBML_HEADERS  # noqa: E402

MODEL_METADATA_HEADERS = [
    "model_id", "source_database", "model_collection", "curated",
    "model_name", "owner_name", "owner_key", "privacy", "saved_date",
    "branch_id", "model_key", "authors", "publication_id",
    "publication_title", "pubmed_id", "doi", "publication_year",
    "citation", "publication_url", "annotation", "model_api_url",
    "model_page_url", "sbml_source_url",
]
PUBLICATION_HEADERS = [
    "model_id", "publication_id", "publication_title", "authors",
    "pubmed_id", "doi", "publication_year", "citation", "publication_url",
]
AUDIT_HEADERS = [
    "Model ID", "Model name", "Collections", "Status",
    "Directly annotated elements", "Annotation links", "SBML SHA256",
    "Model API URL", "SBML source URL", "Error",
]
