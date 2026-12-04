from __future__ import annotations

import csv
import io
import json
import logging
import re
import time
import zipfile
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import libsbml

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "uncurated"
RAW_DIR = DATA_DIR / "raw"
CONFIG_DIR = DATA_DIR / "config"
STATS_DIR = DATA_DIR / "statistics"
RAW_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_DIR.mkdir(parents=True, exist_ok=True)
STATS_DIR.mkdir(parents=True, exist_ok=True)

API = "https://www.biomodels.org"
TIMEOUT = 60
SEARCH_TIMEOUT = 25
PAUSE_SECONDS = 0.15
OUTPUT_CSV = RAW_DIR / "parameters_raw.csv"
MODEL_METADATA_CSV = RAW_DIR / "models_metadata.csv"
FAILED_MODELS_CSV = STATS_DIR / "failed_models.csv"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("biomodels-uncurated-extractor")

session = requests.Session()
retry = Retry(total=3, connect=3, read=2, backoff_factor=0.5,
              status_forcelist=(429, 500, 502, 503, 504), allowed_methods=("GET",))
session.mount("https://", HTTPAdapter(max_retries=retry))
session.headers.update({"User-Agent": "BioModelsParameterResearch/1.0"})

CSV_FIELDS = [
    "model_id", "model_origin", "curated", "model_name", "organism", "authors", "publication_id",
    "publication_title", "cell_type", "tissue", "disease", "pathway",
    "modeling_approach", "model_type", "model_format", "record_type",
    "parameter_id", "parameter_name", "value", "units",
    "compartment", "reaction_id", "sbml_file"
]
MODEL_METADATA_FIELDS = [
    "model_id", "model_origin", "curated", "model_name", "organism", "authors", "publication_id",
    "publication_title", "journal", "publication_year", "publication_url",
    "description", "cell_type", "tissue", "disease", "pathway",
    "modeling_approach", "model_type", "model_format", "submission_id",
    "submitter", "tags",
]

CONTEXT_KEYS = {
    "authors": {"author", "authors", "creator", "creators", "publicationauthor", "publicationauthors"},
    "publication_id": {"publicationid", "pubmedid", "pmid", "doi"},
    "publication_title": {"publicationtitle", "articletitle", "papertitle"},
    "journal": {"journal", "journalname", "publicationjournal"},
    "publication_year": {"publicationyear", "year", "publicationdate"},
    "publication_url": {"publicationurl", "articleurl", "doiurl"},
    "description": {"description", "abstract", "modeldescription"},
    "cell_type": {"celltype", "celltypes", "cellline", "celllines"},
    "tissue": {"tissue", "tissues", "tissuetype"},
    "disease": {"disease", "diseases"},
    "pathway": {"pathway", "pathways"},
    "modeling_approach": {"modelingapproach", "modelapproach", "modellingapproach"},
    "model_type": {"modeltype", "modellingtype", "modelingtype"},
    "model_format": {"modelformat", "format"},
    "submission_id": {"submissionid"},
    "submitter": {"submitter", "submittedby"},
    "tags": {"tag", "tags", "keywords", "keyword"},
}

def _display_values(value: Any) -> list[str]:
    """Flatten API metadata values into readable labels without losing lists."""
    if isinstance(value, (str, int, float)):
        text = str(value).strip()
        return [text] if text else []
    if isinstance(value, list):
        return [label for item in value for label in _display_values(item)]
    if isinstance(value, dict):
        # Prefer a human-readable label over accession/resource fields.
        for key in ("fullName", "full_name", "displayName", "display_name", "name", "label", "title", "value"):
            if value.get(key):
                return _display_values(value[key])
        given = value.get("givenName") or value.get("given_name") or value.get("firstName") or value.get("first_name")
        family = value.get("familyName") or value.get("family_name") or value.get("lastName") or value.get("last_name")
        if given or family:
            return [" ".join(str(part).strip() for part in (given, family) if part).strip()]
    return []

def get_model_context(metadata: dict[str, Any]) -> dict[str, str | None]:
    """Extract named model and publication fields from BioModels metadata."""
    values: dict[str, list[str]] = {field: [] for field in CONTEXT_KEYS}

    def visit(obj: Any, inside_publication: bool = False):
        if isinstance(obj, dict):
            for key, value in obj.items():
                normalized_key = re.sub(r"[^a-z]", "", key.lower())
                if inside_publication:
                    publication_aliases = {
                        "title": "publication_title", "id": "publication_id",
                        "year": "publication_year", "journal": "journal",
                        "url": "publication_url", "doi": "publication_id",
                    }
                    field = publication_aliases.get(normalized_key)
                    if field:
                        values[field].extend(_display_values(value))
                for field, aliases in CONTEXT_KEYS.items():
                    if normalized_key in aliases:
                        values[field].extend(_display_values(value))
                        break
                is_publication = normalized_key in {"publication", "publications", "relatedpublication"}
                visit(value, inside_publication or is_publication)
        elif isinstance(obj, list):
            for value in obj:
                visit(value, inside_publication)

    visit(metadata)
    context: dict[str, str | None] = {}
    for field, entries in values.items():
        # Keep order while removing repeated values found in nested API objects.
        unique = list(dict.fromkeys(entry for entry in entries if entry))
        context[field] = "; ".join(unique) or None
    return context

def search_model_ids(query: str) -> set[str]:
    """Page through a filtered BioModels query instead of downloading its huge ID list."""
    found: set[str] = set()
    offset = 0
    page_size = 500
    while True:
        response = session.get(
            f"{API}/search",
            params={"query": query, "offset": offset, "numResults": page_size,
                    "sort": "id-asc", "format": "json"},
            timeout=SEARCH_TIMEOUT,
        )
        response.raise_for_status()
        page = response.json().get("models", [])
        for item in page:
            model_id = item if isinstance(item, str) else item.get("id") or item.get("modelId")
            if model_id:
                found.add(str(model_id))
        if len(page) < page_size:
            break
        offset += len(page)
        if offset % (page_size * 10) == 0:
            log.info("Search '%s': collected %d model IDs", query, offset)
    return found

def get_all_public_model_ids() -> dict[str, str]:
    # The unfiltered identifier endpoint can return an enormous Path2Models
    # inventory and time out. Search the two relevant categories separately,
    # paging through results and reporting progress as each page is read.
    origins: dict[str, str] = {}
    queries = (
        ("uncurated", '*:* AND curationstatus:"Non-curated"'),
        ("autogenerated", '*:* AND (tags:"auto-generated" OR tags:"Path2Models" OR tags:"PDGSMM")'),
    )
    failures = []
    for origin, query in queries:
        try:
            matches = search_model_ids(query)
            if origin == "autogenerated" and not matches:
                # Some BioModels deployments expose tag as a singular search
                # field or index each generated collection separately.
                for fallback_query in (
                    '*:* AND tag:"auto-generated"',
                    '*:* AND tag:"Path2Models"',
                    '*:* AND tag:"PDGSMM"',
                ):
                    matches.update(search_model_ids(fallback_query))
            for model_id in matches:
                origins[model_id] = origin
            log.info("Found %d %s IDs", len(matches), origin)
        except Exception as exc:
            if origin == "autogenerated":
                # Singular-tag query fallback also handles deployments that do
                # not support an OR expression over tags.
                try:
                    matches = set()
                    for fallback_query in (
                        '*:* AND tag:"auto-generated"',
                        '*:* AND tag:"Path2Models"',
                        '*:* AND tag:"PDGSMM"',
                    ):
                        matches.update(search_model_ids(fallback_query))
                    for model_id in matches:
                        origins[model_id] = origin
                    log.info("Found %d autogenerated IDs through fallback tag searches", len(matches))
                except Exception as fallback_exc:
                    failures.append(f"{origin}: {exc}; fallback: {fallback_exc}")
            else:
                failures.append(f"{origin}: {exc}")
            if failures:
                log.error("BioModels search failed: %s", failures[-1])

    # Some large generated collections expose older IDs as aliases to
    # representative bundles. Include these inventories too; downloads may
    # resolve to their representative model archive.
    for collection in ("p2m", "pdgsmm"):
        try:
            response = session.get(f"{API}/{collection}/missing", params={"format": "json"}, timeout=SEARCH_TIMEOUT)
            response.raise_for_status()
            for model_id in response.json().get("missing", []):
                origins[str(model_id)] = "autogenerated"
        except Exception as exc:
            # These endpoints are supplementary; tagged search remains the
            # primary inventory for the generated branches.
            log.warning("Could not retrieve legacy %s identifiers: %s", collection, exc)

    if failures:
        raise RuntimeError("Could not load a complete uncurated/autogenerated inventory: " + "; ".join(failures))
    if not origins:
        detail = "; ".join(failures) or "BioModels returned no matching records"
        raise RuntimeError(f"No uncurated/autogenerated IDs were loaded: {detail}")

    log.info("Found %d public uncurated/autogenerated model identifiers (%d uncurated, %d autogenerated)",
             len(origins), sum(v == "uncurated" for v in origins.values()),
             sum(v == "autogenerated" for v in origins.values()))
    return dict(sorted(origins.items()))

def get_model_origin(model_id: str, metadata: dict[str, Any], detected_origin: str | None = None) -> str:
    """Distinguish submitted models from Path2Models/autogenerated entries."""
    tags = (get_model_context(metadata).get("tags") or "").lower()
    if detected_origin == "autogenerated" or model_id.startswith("BMID") or "path2models" in tags or "auto-generated" in tags or "autogenerated" in tags or "pdgsmm" in tags:
        return "autogenerated"
    return "uncurated"

def fetch_model_metadata(model_id: str) -> dict[str, Any]:
    try:
        response = session.get(f"{API}/{model_id}?format=json", timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        log.warning("Metadata request failed for %s: %s", model_id, exc)
        return {}

def get_model_organism(metadata: dict[str, Any], xml_text: str) -> str | None:
    keys = ("organism", "organismName", "taxon", "taxonomy")
    def search(obj: Any) -> str | None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k.lower() in {key.lower() for key in keys}:
                    labels = _display_values(v)
                    if labels:
                        return "; ".join(labels)
                found = search(v)
                if found: return found
        elif isinstance(obj, list):
            for v in obj:
                found = search(v)
                if found: return found
        return None
    found = search(metadata)
    if found: return found
    match = re.search(r"(?:taxonomy|taxon|organism)[^>]{0,100}?(?:resource|id|name)?[^>]*>\s*([^<]{2,100})", xml_text, flags=re.IGNORECASE)
    return match.group(1).strip() if match else None

def record_failure(model_id: str, stage: str, detail: str):
    """Add or update one model's extraction failure entry."""
    rows = {}
    if FAILED_MODELS_CSV.exists():
        with FAILED_MODELS_CSV.open(newline="", encoding="utf-8") as handle:
            rows = {row["model_id"]: row for row in csv.DictReader(handle) if row.get("model_id")}
    row = rows.get(model_id, {"model_id": model_id, "stage": "", "details": ""})
    stages = set(filter(None, row["stage"].split(";")))
    details = set(filter(None, row["details"].split("; ")))
    stages.add(stage)
    details.add(detail)
    rows[model_id] = {"model_id": model_id, "stage": ";".join(sorted(stages)), "details": "; ".join(sorted(details))}
    with FAILED_MODELS_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["model_id", "stage", "details"])
        writer.writeheader()
        writer.writerows(rows[key] for key in sorted(rows))

def sbml_unit_to_string(unit_definition: Any) -> str:
    """Render an SBML UnitDefinition as a compact, readable expression."""
    pieces = []
    kind_names = {getattr(libsbml, name): name.lower() for name in dir(libsbml) if name.startswith("UNIT_KIND_")}
    for i in range(unit_definition.getNumUnits()):
        unit = unit_definition.getUnit(i)
        kind = kind_names.get(unit.getKind(), "unknown").replace("unit_kind_", "")
        exponent, multiplier, scale = unit.getExponent(), unit.getMultiplier(), unit.getScale()
        token = kind
        if scale: token = f"{10 ** scale}*{token}"
        if multiplier != 1: token = f"{multiplier}*{token}"
        if exponent != 1: token = f"({token})**{exponent:g}"
        pieces.append(token)
    return " * ".join(pieces) if pieces else unit_definition.getId()

def extract_from_sbml(model_id: str, sbml_path: Path, metadata: dict[str, Any], detected_origin: str | None = None) -> list[dict[str, Any]]:
    document = libsbml.readSBMLFromFile(str(sbml_path))
    model = document.getModel()
    if model is None: return []

    model_name = model.getName() if model.isSetName() else metadata.get("name")
    xml_text = sbml_path.read_text(errors="ignore")
    organism = get_model_organism(metadata, xml_text)
    context = get_model_context(metadata)
    
    # Unit attributes may refer to named <unitDefinition>s. Resolve those IDs
    # once so output contains their definitions instead of opaque references.
    unit_map = {}
    for i in range(model.getNumUnitDefinitions()):
        defn = model.getUnitDefinition(i)
        unit_map[defn.getId()] = sbml_unit_to_string(defn)

    records = []

    # Keep record construction consistent across all element types. The origin
    # and curated flag identify this data branch independently of model IDs.
    model_origin = get_model_origin(model_id, metadata, detected_origin)
    def add_record(record_type: str, parameter_id: str, name: str | None,
                   value: Any, units: str | None, compartment: str | None = None):
        records.append({
            "model_id": model_id, "model_origin": model_origin, "curated": False,
            "model_name": model_name, "organism": organism,
            **context,
            "record_type": record_type, "parameter_id": parameter_id,
            "parameter_name": name, "value": value,
            "units": unit_map.get(units, units) if units else None,
            "compartment": compartment, "reaction_id": None,
            "sbml_file": sbml_path.name, "curated": True,
        })

    # Time units belong to the <model> element (timeUnits in SBML Level 3).
    # This is a metadata record: its value is empty and units holds the unit.
    if model.isSetTimeUnits():
        add_record("time_unit", "model_time", "model time units", None, model.getTimeUnits())

    # Size comes only from <compartment>. Compartment units are preferred;
    # model volumeUnits is the SBML default when the compartment omits units.
    for i in range(model.getNumCompartments()):
        compartment = model.getCompartment(i)
        units = compartment.getUnits() if compartment.isSetUnits() else model.getVolumeUnits() if model.isSetVolumeUnits() else None
        add_record("compartment_size", compartment.getId(), compartment.getName() if compartment.isSetName() else None,
                   compartment.getSize() if compartment.isSetSize() else None, units, compartment.getId())
    # Species quantities and units come only from <species>. SBML stores either
    # initialAmount or initialConcentration; substanceUnits is the declared
    # species unit, with model substanceUnits as its default when omitted.
    for i in range(model.getNumSpecies()):
        species = model.getSpecies(i)
        units = species.getSubstanceUnits() if species.isSetSubstanceUnits() else model.getSubstanceUnits() if model.isSetSubstanceUnits() else None
        add_record("species", species.getId(), species.getName() if species.isSetName() else None,
                   species.getInitialAmount() if species.isSetInitialAmount() else species.getInitialConcentration() if species.isSetInitialConcentration() else None,
                   units, species.getCompartment())

    for i in range(model.getNumParameters()):
        p = model.getParameter(i)
        units = p.getUnits() if p.isSetUnits() else None
        add_record("global_parameter", p.getId(), p.getName() if p.isSetName() else None,
                   p.getValue() if p.isSetValue() else None, units)

    for i in range(model.getNumReactions()):
        rxn = model.getReaction(i)
        if not rxn.isSetKineticLaw(): 
            continue
        law = rxn.getKineticLaw()
        
        # SBML Level 3 calls these LocalParameters. Extract them when the
        # installed libSBML exposes that API; reaction ID keeps them traceable.
        local_params = []
        if hasattr(law, "getNumLocalParameters") and law.getNumLocalParameters() > 0:
            for j in range(law.getNumLocalParameters()):
                local_params.append(law.getLocalParameter(j))

        for p in local_params:
            units = p.getUnits() if p.isSetUnits() else None
            add_record("local_kinetic_parameter", p.getId(), p.getName() if p.isSetName() else None,
                       p.getValue() if p.isSetValue() else None, units)
            records[-1]["reaction_id"] = rxn.getId()

    return records

def main():
    # Process both non-curated submissions and automatically generated models.
    model_origins = get_all_public_model_ids()
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f, MODEL_METADATA_CSV.open("w", newline="", encoding="utf-8") as mf:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        metadata_writer = csv.DictWriter(mf, fieldnames=MODEL_METADATA_FIELDS)
        writer.writeheader()
        metadata_writer.writeheader()

        for index, (model_id, detected_origin) in enumerate(model_origins.items(), start=1):
            log.info("[%d/%d] Processing %s (%s)", index, len(model_origins), model_id, detected_origin)
            metadata = fetch_model_metadata(model_id)
            model_context = get_model_context(metadata)
            model_origin = get_model_origin(model_id, metadata, detected_origin)
            metadata_writer.writerow({
                "model_id": model_id,
                "model_origin": model_origin,
                "curated": False,
                "model_name": metadata.get("name"),
                "organism": get_model_organism(metadata, ""),
                **model_context,
            })
            
            try:
                response = session.get(f"{API}/model/download/{model_id}", timeout=TIMEOUT)
                response.raise_for_status()
                if not response.content.startswith(b"PK"):
                    record_failure(model_id, "no_omex_archive", "Model download was not a ZIP/OMEX archive")
                    continue
                
                # BioModels downloads are OMEX ZIP archives. Parse each SBML
                # document inside the archive and remove the temporary file
                # immediately after extraction to avoid accumulating files.
                with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
                    for member in zf.infolist():
                        if member.is_dir() or not member.filename.lower().endswith((".xml", ".sbml")):
                            continue
                        # Extract directly to memory/temp without saving thousands of OMEX files permanently
                        xml_bytes = zf.read(member)
                        temp_xml = RAW_DIR / f"temp_{model_id}.xml"
                        temp_xml.write_bytes(xml_bytes)
                        records = extract_from_sbml(model_id, temp_xml, metadata, detected_origin)
                        if not records:
                            record_failure(model_id, "no_parseable_sbml", f"No parameter records extracted from {member.filename}")
                        for r in records:
                            writer.writerow({k: r.get(k) for k in CSV_FIELDS})
                        temp_xml.unlink(missing_ok=True)
                f.flush()
                mf.flush()
            except Exception as exc:
                log.warning("Failed processing %s: %s", model_id, exc)
                record_failure(model_id, "model_processing", str(exc))
            
            time.sleep(PAUSE_SECONDS)

if __name__ == "__main__":
    main()
