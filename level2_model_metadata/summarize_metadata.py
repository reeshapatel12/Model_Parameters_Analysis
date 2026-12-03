"""Summarize Level 2 model metadata coverage and annotation by year."""
import csv
from datetime import datetime, timezone
from html.parser import HTMLParser
import re
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "level2"

MODEL_FIELDS = [
    "database",
    "model_id",
    "model_year",
    "model_date",
    "model_year_basis",
    "publication_year",
    "publication_ids",
    "publication_title",
    "has_publication",
    "author_list",
    "author_source",
    "has_author",
    "model_level_annotation_terms",
    "annotation_source",
    "has_model_level_annotation",
    "model_type",
    "model_type_class",
    "has_model_type_metadata",
    "type_source",
    "model_annotation_text",
    "has_model_annotation_text",
    "model_level_annotation_assessed",
    "model_type_assessed",
    "has_explicit_units",
    "explicit_unit_count",
    "units_assessed",
]
COVERAGE_FIELDS = [
    "database",
    "metadata_field",
    "total_models",
    "models_with_field",
    "pct_of_models",
    "models_assessed",
    "pct_of_assessed",
    "source",
    "notes",
]
YEAR_FIELDS = [
    "database",
    "year_basis",
    "year",
    "models",
    "models_assessed",
    "models_with_model_level_annotations",
    "annotated_pct",
    "annotated_pct_of_all_models",
    "assessment_coverage_pct",
]
VCELL_YEAR_FIELDS = [
    "database",
    "year_basis",
    "year",
    "models",
    "models_with_publications",
    "models_with_authors",
    "unique_authors",
    "models_with_annotation_text",
    "annotation_text_pct",
    "models_assessed_for_model_level_annotations",
    "models_with_model_level_annotations",
    "model_level_annotations_pct_of_assessed",
    "model_level_annotations_pct_of_all_models",
    "model_level_annotation_assessment_coverage_pct",
    "models_assessed_for_units",
    "models_with_explicit_units",
    "explicit_units_pct_of_assessed",
    "explicit_units_pct_of_all_models",
    "unit_assessment_coverage_pct",
    "models_assessed_for_type",
    "models_classified_ODE",
    "models_classified_PDE",
    "ODE_pct_of_assessed",
    "PDE_pct_of_assessed",
    "type_assessment_coverage_pct",
]

VCELL_DIR = DATA / "detailed_vcell"
VCELL_METADATA_PATH = VCELL_DIR / "model_metadata.csv"
VCELL_PUBLICATIONS_PATH = VCELL_DIR / "linked_publications.csv"
VCELL_REFERENCES_PATH = VCELL_DIR / "model_references.csv"
VCELL_PARAMETERS_PATH = VCELL_DIR / "parameters.csv"
VCELL_AUDIT_PATH = VCELL_DIR / "model_audit.csv"
VCELL_SBML_CACHE = VCELL_DIR / "sbml_cache"


class BiboAuthorListParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        classes = dict(attrs).get("class", "").split()
        if self.depth:
            self.depth += 1
        elif tag == "div" and "bibo:authorList" in classes:
            self.depth = 1

    def handle_endtag(self, tag):
        if self.depth and tag:
            self.depth -= 1

    def handle_data(self, data):
        if self.depth:
            self.parts.append(data)


def read(path, optional=False):
    if optional and not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def clean(value):
    return " ".join((value or "").split())


def bibo_author_list(notes):
    parser = BiboAuthorListParser()
    parser.feed(notes or "")
    return clean(" ".join(parser.parts))


def is_present(value):
    return clean(value).casefold() not in {"", "—", "–", "-", "none", "n/a", "unknown"}


def year_from_date(value):
    match = re.match(r"^\s*((?:19|20)\d{2})", value or "")
    return match.group(1) if match else ""


def biomodels_model_year(date_row):
    year = year_from_date(date_row.get("dcterms_created", ""))
    return year, "dcterms:created" if year else ""


def vcell_saved_year(value):
    try:
        timestamp = int(value)
        return str(datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc).year)
    except (ValueError, OverflowError, OSError):
        return ""


def vcell_saved_datetime(value):
    try:
        timestamp = int(value)
        return datetime.fromtimestamp(
            timestamp / 1000, tz=timezone.utc
        ).isoformat(timespec="seconds")
    except (ValueError, OverflowError, OSError):
        return ""


def vcell_sbml_type(sbml_path):
    has_pde_term = False
    has_ode_term = False
    for event, element in ET.iterparse(sbml_path, events=("start", "end")):
        if event == "start":
            tag = element.tag
            if not isinstance(tag, str):
                continue
            if "}" in tag:
                namespace, local_name = tag[1:].split("}", 1)
            else:
                namespace, local_name = "", tag
            if "spatial" in namespace.casefold() and local_name in {
                "diffusionCoefficient", "advectionCoefficient",
            }:
                has_pde_term = True
            elif local_name in {"reaction", "rateRule"}:
                has_ode_term = True
        else:
            element.clear()

    if has_pde_term:
        return "PDE", "SBML Spatial diffusion/advection coefficient"
    if has_ode_term:
        return "ODE", "SBML reaction/rate-rule model without spatial diffusion/advection"
    return "", "SBML parsed; no ODE/PDE classification evidence"


def explicit_unit(value):
    return clean(value).casefold() not in {
        "",
        "not explicitly declared",
        "unit not explicitly declared",
        "not declared",
        "none",
        "n/a",
        "na",
        "unknown",
        "null",
    }


def parse_bool(value):
    return str(value).strip().casefold() in {"true", "1", "yes"}


def type_class(value):
    value = clean(value).casefold()
    if not is_present(value):
        return ""
    if re.search(r"\bpde\b|partial differential equation", value):
        return "PDE"
    if re.search(r"\bode\b|ordinary differential equation", value):
        return "ODE"
    return "Other" if value else ""


def model_row(
    database,
    model_id,
    year="",
    model_date="",
    year_basis="",
    publication_year="",
    publication_ids="",
    publication_title="",
    has_publication=False,
    author_list="",
    author_source="",
    annotation_terms="",
    annotation_source="",
    model_type="",
    type_source="",
):
    raw_type = clean(model_type)
    return {
        "database": database,
        "model_id": clean(model_id),
        "model_year": year,
        "model_date": model_date,
        "model_year_basis": year_basis,
        "publication_year": publication_year,
        "publication_ids": publication_ids,
        "publication_title": publication_title,
        "has_publication": has_publication,
        "author_list": clean(author_list),
        "author_source": author_source,
        "has_author": is_present(author_list),
        "model_level_annotation_terms": clean(annotation_terms),
        "annotation_source": annotation_source,
        "has_model_level_annotation": is_present(annotation_terms),
        "model_type": raw_type,
        "model_type_class": type_class(raw_type),
        "has_model_type_metadata": is_present(raw_type),
        "type_source": type_source,
        "model_annotation_text": "",
        "has_model_annotation_text": "",
        "model_level_annotation_assessed": "",
        "model_type_assessed": "",
        "has_explicit_units": "",
        "explicit_unit_count": "",
        "units_assessed": "",
    }


def cellml_publication_year(row, source_metadata):
    return (
        source_metadata.get("publication_year", "")
        or row.get("publication_year", "")
    )


def write_csv(path, fieldnames, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)


def build_records():
    curated = read(DATA / "curated/raw/models_metadata.csv")
    cellml = read(DATA / "physiome/raw/models_metadata.csv")
    cellml_source_rows = read(
        DATA / "physiome/raw/cellml_source_metadata.csv", optional=True
    )
    cellml_source_by_id = {
        row["model_id"]: row for row in cellml_source_rows if row.get("model_id")
    }
    vcell = read(VCELL_METADATA_PATH)
    vcell_publications = read(VCELL_PUBLICATIONS_PATH)
    vcell_references = read(VCELL_REFERENCES_PATH)
    vcell_parameters = read(VCELL_PARAMETERS_PATH)
    vcell_audit = read(VCELL_AUDIT_PATH)
    vcell_publications_by_id = {}
    for row in vcell_publications:
        vcell_publications_by_id.setdefault(row.get("model_id", ""), []).append(row)
    vcell_references_by_id = {}
    for row in vcell_references:
        vcell_references_by_id.setdefault(row.get("Model", ""), []).append(row)
    vcell_audit_by_id = {
        row.get("Model ID", ""): row for row in vcell_audit
        if row.get("Model ID")
    }
    vcell_unit_rows_by_id = {}
    for row in vcell_parameters:
        model_id = row.get("Model", "").strip()
        if model_id and explicit_unit(row.get("Units", "")):
            vcell_unit_rows_by_id[model_id] = (
                vcell_unit_rows_by_id.get(model_id, 0) + 1
            )
    jws = read(DATA / "jws/model_inventory.csv")
    jws_online = read(DATA / "jws/online_model_metadata.csv", optional=True)
    jws_online_by_id = {
        row["model_id"]: row for row in jws_online if row.get("model_id")
    }
    bmdb_annotations = read(DATA / "curated/annotations/curated_biomodel_annotations.csv")
    cellml_annotations = read(DATA / "detailed_cellml/cellml_annotations_values.csv")
    jws_references = read(DATA / "jws/model_references.csv")
    date_rows = read(DATA / "level1/bmdb_curated_created_dates.csv", optional=True)

    dates_by_id = {row["model_id"]: row for row in date_rows if row.get("model_id")}
    bmdb_annotation_by_id = {}
    for row in bmdb_annotations:
        terms = [row.get(key, "").strip() for key in ("go", "taxonomy", "mamo")]
        bmdb_annotation_by_id[row.get("biomodel_id", "")] = "; ".join(term for term in terms if term)

    cellml_annotation_by_file = {}
    cellml_model_annotations = [
        row for row in cellml_annotations if row.get("Element type") == "Model"
    ]
    for row in cellml_model_annotations:
        match = re.search(
            r"/e/[^/]+/(.+?\.cellml)/source_text",
            row.get("Annotation source", ""),
        )
        if not match:
            continue
        source_file = match.group(1)
        term = "; ".join(
            value for value in (row.get("Annotation relation", ""), row.get("Database ID", ""))
            if is_present(value)
        )
        if term:
            cellml_annotation_by_file.setdefault(source_file, set()).add(term)

    jws_annotation_by_id = {}
    for row in jws_references:
        model_id = row.get("Model", "").strip()
        term = ":".join(
            value for value in (
                row.get("Qualifier", ""),
                row.get("Database", ""),
                row.get("Database ID", ""),
            ) if value
        )
        if model_id and term:
            jws_annotation_by_id.setdefault(model_id, []).append(term)

    cellml_audit = read(DATA / "detailed_cellml/cellml_model_audit.csv")
    cellml_annotation_assessed = len({
        row.get("Model ID", "").strip()
        for row in cellml_audit
        if row.get("Model ID", "").strip()
    })
    cellml_annotation_assessed_ids = {
        row.get("Model ID", "").strip()
        for row in cellml_audit
        if row.get("Model ID", "").strip()
    }
    cellml_date_assessed = sum(
        row.get("date_status") in {"found", "not_found"}
        for row in cellml_source_rows
    )
    cellml_author_assessed = sum(
        row.get("author_status") in {"found", "no_authors"}
        for row in cellml_source_rows
    )

    records = []
    for row in jws:
        model_id = row.get("Model", "").strip()
        online = jws_online_by_id.get(model_id, {})
        raw_type = row.get("Model type", "")
        references = "; ".join(jws_annotation_by_id.get(model_id, []))
        created = online.get("model_created_date", "")
        publication_ids = online.get("publication_ids", "")
        publication_title = online.get("publication_title", "")
        model_record = model_row(
            "JWS", model_id,
            year=year_from_date(created),
            year_basis="JWS SBML dcterms:created" if year_from_date(created) else "",
            publication_year=online.get("publication_year", ""),
            publication_ids=publication_ids,
            publication_title=publication_title,
            has_publication=online.get("has_publication", "").casefold() == "true",
            author_list=online.get("author_list", ""),
            author_source=online.get("author_source", ""),
            annotation_terms=references,
            annotation_source=(
                "Direct model-level RDF annotations in downloaded JWS SBML"
                if jws_online else "data/jws/model_references.csv"
            ),
            model_type=raw_type,
            type_source="data/jws/model_inventory.csv Model type",
        )
        model_record["model_level_annotation_assessed"] = (
            online.get("sbml_fetch_status") == "ok" if jws_online else True
        )
        records.append(model_record)

    for row in curated:
        model_id = row.get("model_id", "").strip()
        date_row = dates_by_id.get(model_id, {})
        year, year_basis = biomodels_model_year(date_row)
        publication_title = row.get("publication_title", "")
        publication_ids = row.get("publication_id", "")
        if publication_ids.strip() == model_id:
            publication_ids = ""
        author_list = bibo_author_list(row.get("description", ""))
        raw_type = row.get("model_type", "") or row.get("modeling_approach", "")
        model_record = model_row(
            "BMDB curated", model_id,
            year=year,
            year_basis=year_basis,
            publication_year=row.get("publication_year", ""),
            publication_ids=publication_ids,
            publication_title=publication_title,
            has_publication=any(is_present(row.get(key, "")) for key in
                                ("publication_title", "journal", "publication_url"))
                              or is_present(publication_ids),
            author_list=author_list,
            author_source="bibo:authorList in BioModels model notes",
            annotation_terms=bmdb_annotation_by_id.get(model_id, ""),
            annotation_source="model-level GO, taxonomy, and MAMO fields",
            model_type=raw_type,
            type_source="BioModels model_type/modeling_approach metadata",
        )
        model_record["model_level_annotation_assessed"] = True
        records.append(model_record)

    for row in cellml:
        model_id = row.get("model_id", "").strip()
        source_metadata = cellml_source_by_id.get(model_id, {})
        source_file = row.get("source_file", "").strip()
        annotation_terms = "; ".join(sorted(cellml_annotation_by_file.get(source_file, set())))
        publication_ids = row.get("publication_id", "")
        publication_title = row.get("publication_title", "")
        source_file_date = source_metadata.get("source_view_file_date", "")
        publication_year = cellml_publication_year(row, source_metadata)
        model_year = year_from_date(source_file_date)
        author_list = source_metadata.get("authors", "") or row.get("authors", "")
        model_record = model_row(
            "CellML (Physiome)", model_id,
            year=model_year,
            year_basis="PMR source-view file date" if model_year else "",
            publication_year=publication_year,
            publication_ids=publication_ids,
            publication_title=publication_title,
            has_publication=any(is_present(row.get(key, "")) for key in
                                ("publication_id", "publication_title", "citation"))
                              or is_present(publication_year),
            author_list=author_list,
            author_source="CellML source XML dc:creator metadata",
            annotation_terms=annotation_terms,
            annotation_source="CellML model-level annotation records linked by source file",
            model_type=row.get("model_type", "") or row.get("modeling_approach", ""),
            type_source="Physiome model metadata",
        )
        model_record["model_level_annotation_assessed"] = (
            model_id in cellml_annotation_assessed_ids
        )
        records.append(model_record)

    for row in vcell:
        model_id = row.get("model_id", "").strip()
        year = vcell_saved_year(row.get("saved_date", ""))
        model_date = vcell_saved_datetime(row.get("saved_date", ""))
        publications = vcell_publications_by_id.get(model_id, [])
        publication_id_values = []
        for pub in publications:
            for field, prefix in (
                ("publication_id", ""),
                ("pubmed_id", "PMID:"),
                ("doi", "DOI:"),
            ):
                value = clean(pub.get(field, ""))
                if is_present(value):
                    publication_id_values.append(f"{prefix}{value}")
        publication_ids = "; ".join(dict.fromkeys(publication_id_values))
        publication_title = "; ".join(dict.fromkeys(
            clean(pub.get("publication_title", "")) for pub in publications
            if is_present(pub.get("publication_title", ""))
        ))
        publication_year = "; ".join(dict.fromkeys(
            clean(pub.get("publication_year", "")) for pub in publications
            if is_present(pub.get("publication_year", ""))
        ))
        author_list = clean(row.get("authors", "")) or "; ".join(
            dict.fromkeys(
                clean(pub.get("authors", "")) for pub in publications
                if is_present(pub.get("authors", ""))
            )
        )
        has_publication = any(
            is_present(pub.get(field, ""))
            for pub in publications
            for field in (
                "publication_id", "publication_title", "pubmed_id", "doi",
                "citation", "publication_url",
            )
        )
        references = vcell_references_by_id.get(model_id, [])
        annotation_terms = "; ".join(dict.fromkeys(
            ":".join(
                clean(ref.get(field, ""))
                for field in ("Qualifier", "Database", "Database ID")
                if is_present(ref.get(field, ""))
            )
            for ref in references
        ))
        audit_status = vcell_audit_by_id.get(model_id, {}).get("Status", "")
        sbml_assessed = audit_status in {"ok", "PARTIAL"}
        unit_count = vcell_unit_rows_by_id.get(model_id, 0)
        if sbml_assessed:
            sbml_path = VCELL_SBML_CACHE / f"{model_id}.sbml"
            if not sbml_path.exists():
                raise FileNotFoundError(
                    f"VCell audit marks {model_id} as SBML-extracted, "
                    f"but its cached SBML is missing: {sbml_path}"
                )
            model_type, type_source = vcell_sbml_type(sbml_path)
        else:
            model_type = ""
            type_source = "SBML unavailable; type not assessed"

        model_record = model_row(
            "VCDB (VCell)", model_id,
            year=year,
            model_date=model_date,
            year_basis="VCell saved_date (UTC)" if year else "",
            publication_year=publication_year or row.get("publication_year", ""),
            publication_ids=publication_ids or "; ".join(
                value for value in (
                    row.get("publication_id", ""),
                    f"PMID:{row['pubmed_id']}" if is_present(row.get("pubmed_id", "")) else "",
                    f"DOI:{row['doi']}" if is_present(row.get("doi", "")) else "",
                ) if is_present(value)
            ),
            publication_title=publication_title or row.get("publication_title", ""),
            has_publication=has_publication or any(
                is_present(row.get(key, ""))
                for key in ("publication_id", "doi", "pubmed_id",
                            "publication_title", "citation")
            ),
            author_list=author_list,
            author_source=(
                "Authors on linked VCell publications; not verified model creators"
            ),
            annotation_terms=annotation_terms,
            annotation_source="Direct model-level RDF references in extracted SBML",
            model_type=model_type,
            type_source=type_source,
        )
        model_record.update({
            "model_annotation_text": clean(row.get("annotation", "")),
            "has_model_annotation_text": is_present(row.get("annotation", "")),
            "model_level_annotation_assessed": sbml_assessed,
            "model_type_assessed": sbml_assessed,
            "has_explicit_units": bool(unit_count) if sbml_assessed else "",
            "explicit_unit_count": unit_count if sbml_assessed else "",
            "units_assessed": sbml_assessed,
        })
        records.append(model_record)

    jws_sbml_assessed = sum(
        row.get("sbml_fetch_status") == "ok" for row in jws_online
    ) if jws_online else len(jws)
    jws_models_with_dates = sum(
        is_present(row.get("model_created_date", "")) for row in jws_online
    )
    jws_manuscripts_assessed = sum(
        row.get("manuscript_fetch_status") in {
            "ok", "no_manuscript_link", "no_manuscript_link_page_confirmed"
        }
        for row in jws_online
    ) if jws_online else 0
    vcell_assessed_count = sum(
        row.get("Status") in {"ok", "PARTIAL"} for row in vcell_audit
    )
    return records, {
        "JWS": {
            "model_count": len(jws),
            "annotation_assessed": jws_sbml_assessed,
            "assessed_by_field": {
                "model_year": jws_sbml_assessed,
                "publication_year": jws_manuscripts_assessed,
                "publication": jws_manuscripts_assessed,
                "author": jws_manuscripts_assessed,
                "model_level_annotations": jws_sbml_assessed,
            } if jws_online else {},
            "unavailable_fields": set() if jws_online else {
                "model_year", "publication_year", "publication", "author"
            },
            "author_source": (
                "JWS SBML model dcterms:creator; otherwise linked manuscript authors"
                if jws_online else "No author field in local JWS inventory"
            ),
            "publication_source": (
                "JWS REST API linked manuscript metadata"
                if jws_online else "No publication metadata in local model inventory"
            ),
            "year_source": (
                "JWS SBML dcterms:created when present; no separate model upload "
                "date is exposed, and publication year is stored separately"
                if jws_online else "No upload/creation date in local JWS inventory"
            ),
            "type_source": "JWS inventory Model type; no ODE/PDE labels",
            "annotation_source": (
                "Direct model-level RDF in downloaded JWS SBML"
                if jws_online else "Model References table"
            ),
            "field_notes": {
                "author": (
                    "SBML model creators are used when present; otherwise the names "
                    "are authors of the associated publication, not verified uploaders."
                ),
                "model_year": (
                    "JWS model date comes from SBML dcterms:created when present; "
                    "publication year is listed separately."
                    if jws_models_with_dates else
                    "No JWS model creation date was found in successfully parsed "
                    "SBML; publication year is listed separately."
                ),
                "model_level_annotations": (
                    "Only RDF annotations on the SBML model itself are counted, "
                    "not annotations on species, reactions, or compartments."
                ),
            },
        },
        "BMDB curated": {
            "model_count": len(curated),
            "annotation_assessed": len(curated),
            "author_source": "bibo:authorList extracted from model notes",
            "publication_source": "BioModels publication title/journal metadata",
            "year_source": (
                "SBML model dcterms:created only; site submission date is not "
                "used as a model-year fallback"
            ),
            "type_source": "BioModels model_type/modeling_approach metadata",
            "annotation_source": "Model-level GO/taxonomy/MAMO table",
            "field_notes": {
                "model_year": (
                    "Models without dcterms:created in the SBML are left "
                    "undated; site submission dates are retained separately."
                ),
            },
        },
        "CellML (Physiome)": {
            "model_count": len(cellml),
            "annotation_assessed": cellml_annotation_assessed,
            "assessed_by_field": {
                "model_year": cellml_date_assessed,
                "author": cellml_author_assessed,
            },
            "unavailable_fields": {
                field for field, assessed in (
                    ("model_year", cellml_date_assessed),
                    ("author", cellml_author_assessed),
                )
                if not assessed
            },
            "author_source": "CellML source XML dc:creator metadata",
            "publication_source": (
                "PMR source XML bqs:JournalArticle/dcterms:issued; "
                "exposure original-publication citation when absent"
            ),
            "year_source": "PMR source-view file date (workspace revision)",
            "type_source": "Physiome model metadata model_type/modeling_approach",
            "annotation_source": "CellML model-level annotation records",
        },
        "VCDB (VCell)": {
            "model_count": len(vcell),
            "annotation_assessed": vcell_assessed_count,
            "assessed_by_field": {
                "model_level_annotations": vcell_assessed_count,
                "model_type_metadata": vcell_assessed_count,
                "type_ODE_or_PDE": vcell_assessed_count,
            },
            "author_source": (
                "Authors on linked VCell publications; not verified model creators"
            ),
            "publication_source": "VCell linked_publications.csv",
            "year_source": (
                "VCell savedDate converted to UTC; saved timestamp is a date proxy, "
                "not a verified original creation date"
            ),
            "type_source": (
                "Extracted SBML: Spatial diffusion/advection coefficient => PDE; "
                "reaction/rate-rule model without those coefficients => ODE"
            ),
            "annotation_source": "Direct model-level RDF references in extracted SBML",
            "field_notes": {
                "model_level_annotations": (
                    "Assessed only for models whose SBML was successfully extracted; "
                    "VCell free-text annotation is reported separately."
                ),
                "model_type_metadata": (
                    "Derived from parsed SBML structure, not a VCell-provided type field."
                ),
                "type_ODE_or_PDE": (
                    "PDE requires an SBML Spatial diffusion/advection coefficient; "
                    "ODE requires a reaction or rate rule without such a coefficient. "
                    "Models without extracted SBML are unassessed."
                ),
                "author": (
                    "Names are linked publication authors; they are not verified "
                    "VCell model creators."
                ),
                "model_year": (
                    "VCell savedDate is converted to UTC and used as a repository "
                    "saved-date proxy; it is not guaranteed to be the original "
                    "model creation date."
                ),
            },
        },
    }


def build_coverage(records, source_info):
    coverage = []
    field_checks = (
        ("model_year", lambda row: is_present(row["model_year"]),
         lambda info: info["year_source"],
         "Model year from the available database date; exact basis is retained per model."),
        ("publication_year", lambda row: is_present(row["publication_year"]),
         lambda info: info["publication_source"],
         "Publication year is reported separately from model upload/creation year."),
        ("publication", lambda row: row["has_publication"],
         lambda info: info["publication_source"],
         "At least one publication identifier, title, journal, or citation is present."),
        ("model_level_annotations", lambda row: row["has_model_level_annotation"],
         lambda info: info["annotation_source"],
         "Only annotations attached to the model itself are counted."),
        ("author", lambda row: row["has_author"],
         lambda info: info["author_source"],
         "Presence of the requested source-specific author field."),
        ("model_type_metadata", lambda row: row["has_model_type_metadata"],
         lambda info: info["type_source"],
         "Any non-placeholder model type metadata, including non-ODE/PDE categories."),
        ("type_ODE_or_PDE", lambda row: row["model_type_class"] in {"ODE", "PDE"},
         lambda info: info["type_source"],
         "Only explicit ODE/PDE labels are classified; no type is inferred from file format."),
    )
    for database, info in source_info.items():
        rows = [row for row in records if row["database"] == database]
        total = info["model_count"]
        for field, check, source, notes in field_checks:
            unavailable = field in info.get("unavailable_fields", set())
            notes = info.get("field_notes", {}).get(field, notes)
            count = "" if unavailable else sum(check(row) for row in rows)
            assessed = (
                0 if unavailable
                else info.get("assessed_by_field", {}).get(
                    field,
                    info["annotation_assessed"]
                    if field == "model_level_annotations" else total,
                )
            )
            coverage.append({
                "database": database,
                "metadata_field": field,
                "total_models": total,
                "models_with_field": count,
                "pct_of_models": round(100 * count / total, 2)
                if total and not unavailable else "",
                "models_assessed": assessed,
                "pct_of_assessed": round(100 * count / assessed, 2)
                if assessed and not unavailable else "",
                "source": source(info),
                "notes": notes,
            })
    return coverage


def build_year_summary(records):
    groups = {}
    for row in records:
        year = row["model_year"]
        if not year:
            continue
        key = (row["database"], row["model_year_basis"], year)
        counts = groups.setdefault(key, [0, 0, 0])
        counts[0] += 1
        assessed = (
            parse_bool(row["model_level_annotation_assessed"])
            if row["model_level_annotation_assessed"] != "" else True
        )
        if assessed:
            counts[1] += 1
            counts[2] += parse_bool(row["has_model_level_annotation"])
    return [
        {
            "database": database,
            "year_basis": year_basis,
            "year": year,
            "models": total,
            "models_assessed": assessed,
            "models_with_model_level_annotations": annotated,
            "annotated_pct": percentage(annotated, assessed),
            "annotated_pct_of_all_models": percentage(annotated, total),
            "assessment_coverage_pct": percentage(assessed, total),
        }
        for (database, year_basis, year), (total, assessed, annotated)
        in sorted(groups.items())
    ]


def percentage(numerator, denominator):
    return round(100 * numerator / denominator, 2) if denominator else ""


def build_vcell_year_summary(records):
    vcell_rows = [row for row in records if row["database"] == "VCDB (VCell)"]
    groups = {}
    for row in vcell_rows:
        year = row["model_year"] or "Undated"
        year_basis = row["model_year_basis"] or "No saved date"
        groups.setdefault((year_basis, year), []).append(row)

    summaries = []
    for (year_basis, year), rows in sorted(
        groups.items(),
        key=lambda item: (
            item[0][1] == "Undated",
            int(item[0][1]) if item[0][1].isdigit() else 0,
        ),
    ):
        model_count = len(rows)
        annotated_assessed = sum(
            parse_bool(row["model_level_annotation_assessed"]) for row in rows
        )
        annotated = sum(
            parse_bool(row["has_model_level_annotation"]) for row in rows
        )
        units_assessed = sum(parse_bool(row["units_assessed"]) for row in rows)
        models_with_units = sum(
            parse_bool(row["units_assessed"])
            and parse_bool(row["has_explicit_units"])
            for row in rows
        )
        type_assessed = sum(parse_bool(row["model_type_assessed"]) for row in rows)
        models_ode = sum(row["model_type_class"] == "ODE" for row in rows)
        models_pde = sum(row["model_type_class"] == "PDE" for row in rows)
        authors = {
            author.strip().casefold()
            for row in rows
            for author in row["author_list"].split(";")
            if author.strip()
        }
        summaries.append({
            "database": "VCDB (VCell)",
            "year_basis": year_basis,
            "year": year,
            "models": model_count,
            "models_with_publications": sum(
                parse_bool(row["has_publication"]) for row in rows
            ),
            "models_with_authors": sum(
                parse_bool(row["has_author"]) for row in rows
            ),
            "unique_authors": len(authors),
            "models_with_annotation_text": sum(
                parse_bool(row["has_model_annotation_text"]) for row in rows
            ),
            "annotation_text_pct": percentage(
                sum(parse_bool(row["has_model_annotation_text"]) for row in rows),
                model_count,
            ),
            "models_assessed_for_model_level_annotations": annotated_assessed,
            "models_with_model_level_annotations": annotated,
            "model_level_annotations_pct_of_assessed": percentage(
                annotated, annotated_assessed
            ),
            "model_level_annotations_pct_of_all_models": percentage(
                annotated, model_count
            ),
            "model_level_annotation_assessment_coverage_pct": percentage(
                annotated_assessed, model_count
            ),
            "models_assessed_for_units": units_assessed,
            "models_with_explicit_units": models_with_units,
            "explicit_units_pct_of_assessed": percentage(
                models_with_units, units_assessed
            ),
            "explicit_units_pct_of_all_models": percentage(
                models_with_units, model_count
            ),
            "unit_assessment_coverage_pct": percentage(
                units_assessed, model_count
            ),
            "models_assessed_for_type": type_assessed,
            "models_classified_ODE": models_ode,
            "models_classified_PDE": models_pde,
            "ODE_pct_of_assessed": percentage(models_ode, type_assessed),
            "PDE_pct_of_assessed": percentage(models_pde, type_assessed),
            "type_assessment_coverage_pct": percentage(
                type_assessed, model_count
            ),
        })
    return summaries


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    records, source_info = build_records()
    coverage = build_coverage(records, source_info)
    by_year = build_year_summary(records)
    vcell_by_year = build_vcell_year_summary(records)
    write_csv(OUT / "model_metadata_by_model.csv", MODEL_FIELDS, records)
    write_csv(OUT / "metadata_coverage.csv", COVERAGE_FIELDS, coverage)
    write_csv(OUT / "model_level_annotations_by_year.csv", YEAR_FIELDS, by_year)
    write_csv(
        OUT / "vcell_statistics_by_year.csv", VCELL_YEAR_FIELDS, vcell_by_year
    )
    print(f"Wrote {len(records)} per-model metadata rows and "
          f"{len(coverage)} metadata coverage rows to {OUT}; "
          f"{len(vcell_by_year)} VCell year-statistics rows")


if __name__ == "__main__":
    main()
