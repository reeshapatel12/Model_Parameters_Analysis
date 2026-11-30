"""Summarize Level 2 model metadata coverage and annotation by year."""
import csv
from datetime import datetime, timezone
from html.parser import HTMLParser
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "level2"

MODEL_FIELDS = [
    "database",
    "model_id",
    "model_year",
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
    "models_with_model_level_annotations",
    "annotated_pct",
]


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


def vcell_saved_year(value):
    try:
        timestamp = int(value)
        return str(datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc).year)
    except (ValueError, OverflowError, OSError):
        return ""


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
    }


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
    vcell = read(DATA / "vcell/raw/models_metadata.csv")
    jws = read(DATA / "jws/model_inventory.csv")
    jws_online = read(DATA / "jws/online_model_metadata.csv", optional=True)
    jws_online_by_id = {
        row["model_id"]: row for row in jws_online if row.get("model_id")
    }
    bmdb_annotations = read(DATA / "curated/annotations/curated_biomodel_annotations.csv")
    cellml_annotations = read(DATA / "detailed_cellml/cellml_annotations_values.csv")
    jws_references = read(DATA / "jws/model_references.csv")
    date_rows = read(DATA / "level1/bmdb_curated_created_dates.csv", optional=True)
    site_rows = read(DATA / "level1/biomodels_site_inventory.csv", optional=True)

    dates_by_id = {row["model_id"]: row for row in date_rows if row.get("model_id")}
    site_by_id = {row["model_id"]: row for row in site_rows if row.get("model_id")}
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
        records.append(model_row(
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
        ))

    for row in curated:
        model_id = row.get("model_id", "").strip()
        date_row = dates_by_id.get(model_id, {})
        site_row = site_by_id.get(model_id, {})
        created = date_row.get("dcterms_created", "")
        submission = date_row.get("site_submission_date", "") or site_row.get("site_submission_date", "")
        year = year_from_date(created) or year_from_date(submission)
        year_basis = (
            "dcterms:created" if year_from_date(created)
            else "BioModels site submissionDate" if year_from_date(submission)
            else ""
        )
        publication_title = row.get("publication_title", "")
        publication_ids = row.get("publication_id", "")
        if publication_ids.strip() == model_id:
            publication_ids = ""
        author_list = bibo_author_list(row.get("description", ""))
        raw_type = row.get("model_type", "") or row.get("modeling_approach", "")
        records.append(model_row(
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
        ))

    for row in cellml:
        model_id = row.get("model_id", "").strip()
        source_metadata = cellml_source_by_id.get(model_id, {})
        source_file = row.get("source_file", "").strip()
        annotation_terms = "; ".join(sorted(cellml_annotation_by_file.get(source_file, set())))
        publication_ids = row.get("publication_id", "")
        publication_title = row.get("publication_title", "")
        source_file_date = source_metadata.get("source_view_file_date", "")
        model_year = year_from_date(source_file_date)
        author_list = source_metadata.get("authors", "") or row.get("authors", "")
        records.append(model_row(
            "CellML (Physiome)", model_id,
            year=model_year,
            year_basis="PMR source-view file date" if model_year else "",
            publication_year=row.get("publication_year", ""),
            publication_ids=publication_ids,
            publication_title=publication_title,
            has_publication=any(is_present(row.get(key, "")) for key in
                                ("publication_id", "publication_title", "citation")),
            author_list=author_list,
            author_source="CellML source XML dc:creator metadata",
            annotation_terms=annotation_terms,
            annotation_source="CellML model-level annotation records linked by source file",
            model_type=row.get("model_type", "") or row.get("modeling_approach", ""),
            type_source="Physiome model metadata",
        ))

    for row in vcell:
        model_id = row.get("model_id", "").strip()
        year = vcell_saved_year(row.get("saved_date", ""))
        records.append(model_row(
            "VCDB (VCell)", model_id,
            year=year,
            year_basis="VCell saved_date (UTC)" if year else "",
            publication_year=row.get("publication_year", ""),
            publication_ids="; ".join(value for value in
                                      (row.get("publication_id", ""), row.get("doi", ""),
                                       row.get("pubmed_id", "")) if is_present(value)),
            publication_title=row.get("publication_title", ""),
            has_publication=any(is_present(row.get(key, "")) for key in
                                ("publication_id", "doi", "pubmed_id",
                                 "publication_title", "citation")),
            author_list=row.get("authors", ""),
            author_source="data/vcell/raw/models_metadata.csv authors",
            annotation_terms=row.get("annotation", ""),
            annotation_source="data/vcell/raw/models_metadata.csv annotation field",
            model_type=row.get("model_type", ""),
            type_source="VCell model metadata",
        ))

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
            "year_source": "dcterms:created, then site submission date",
            "type_source": "BioModels model_type/modeling_approach metadata",
            "annotation_source": "Model-level GO/taxonomy/MAMO table",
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
            "publication_source": "Physiome model metadata publication_id/title",
            "year_source": "PMR source-view file date (workspace revision)",
            "type_source": "Physiome model metadata model_type/modeling_approach",
            "annotation_source": "CellML model-level annotation records",
        },
        "VCDB (VCell)": {
            "model_count": len(vcell),
            "annotation_assessed": len(vcell),
            "author_source": "VCell model metadata authors field",
            "publication_source": "VCell publication, DOI, and PubMed fields",
            "year_source": "VCell saved_date in UTC",
            "type_source": "VCell model metadata model_type",
            "annotation_source": "VCell model metadata annotation field",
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
        counts = groups.setdefault(key, [0, 0])
        counts[0] += 1
        counts[1] += bool(row["has_model_level_annotation"])
    return [
        {
            "database": database,
            "year_basis": year_basis,
            "year": year,
            "models": total,
            "models_with_model_level_annotations": annotated,
            "annotated_pct": round(100 * annotated / total, 2) if total else "",
        }
        for (database, year_basis, year), (total, annotated) in sorted(groups.items())
    ]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    records, source_info = build_records()
    coverage = build_coverage(records, source_info)
    by_year = build_year_summary(records)
    write_csv(OUT / "model_metadata_by_model.csv", MODEL_FIELDS, records)
    write_csv(OUT / "metadata_coverage.csv", COVERAGE_FIELDS, coverage)
    write_csv(OUT / "model_level_annotations_by_year.csv", YEAR_FIELDS, by_year)
    print(f"Wrote {len(records)} per-model metadata rows and "
          f"{len(coverage)} metadata coverage rows to {OUT}")


if __name__ == "__main__":
    main()
