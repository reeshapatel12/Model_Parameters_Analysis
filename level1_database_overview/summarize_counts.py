"""Summarize Level 1 inventory, annotation, author, and unit counts."""
import csv
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "level1"

OUTPUT_FIELDS = [
    "database",
    "models",
    "authors",
    "models_with_author_metadata",
    "author_source",
    "models_with_annotations",
    "annotation_denominator",
    "models_with_annotations_pct",
    "annotation_pct_of_assessed_models",
    "annotation_assessment_coverage_pct",
    "annotation_source",
    "models_with_units",
    "models_with_units_pct",
    "models_assessed_for_units",
    "models_with_units_pct_of_assessed_models",
    "unit_assessment_coverage_pct",
    "unit_source",
    "models_with_dcterms_created",
    "models_with_source_view_file_date",
    "last_dcterms_created",
    "latest_model_date",
    "latest_model_date_basis",
    "year_distribution",
]


def read(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def unique_ids(rows, key):
    return {row.get(key, "").strip() for row in rows if row.get(key, "").strip()}


def author_metrics(rows, key):
    if key is None:
        return "", ""
    names = {
        name.strip().casefold()
        for row in rows
        for name in row.get(key, "").split(";")
        if name.strip()
    }
    models_with_authors = sum(bool(row.get(key, "").strip()) for row in rows)
    return len(names), models_with_authors


def has_explicit_unit(value):
    return value.strip().casefold() not in {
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


def models_with_units(rows, model_key, unit_key):
    return {
        row.get(model_key, "").strip()
        for row in rows
        if row.get(model_key, "").strip()
        and has_explicit_unit(row.get(unit_key, ""))
    }


def latest_vcell_saved_date(rows):
    timestamps = []
    for row in rows:
        try:
            timestamps.append(int(row.get("saved_date", "")))
        except ValueError:
            continue
    if not timestamps:
        return ""
    return datetime.fromtimestamp(max(timestamps) / 1000, tz=timezone.utc).isoformat()


def percentage(numerator, denominator):
    if numerator == "" or denominator == "" or not denominator:
        return ""
    return round(100 * numerator / denominator, 2)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    curated = read(DATA / "curated/raw/models_metadata.csv")
    curated_audit = read(DATA / "detailed_curated/model_inventory.csv")
    curated_annotation_ids = {
        row["Model"].strip()
        for row in curated_audit
        if row.get("Model", "").strip()
        and int(row.get("Directly annotated elements") or 0) > 0
    }
    curated_assessed_ids = {
        row["Model"].strip()
        for row in curated_audit
        if row.get("Model", "").strip() and row.get("Download status") == "ok"
    }
    vcell_dir = DATA / "detailed_vcell"
    vcell = read(vcell_dir / "model_metadata.csv")
    vcell_audit = read(vcell_dir / "model_audit.csv")
    vcell_assessed_ids = {
        row.get("Model ID", "").strip()
        for row in vcell_audit
        if row.get("Status") in {"ok", "PARTIAL"} and row.get("Model ID", "").strip()
    }
    vcell_annotated_ids = unique_ids(
        read(vcell_dir / "annotated_elements.csv"), "Model"
    )
    physiome = read(DATA / "physiome/raw/models_metadata.csv")
    cellml_source_path = DATA / "physiome/raw/cellml_source_metadata.csv"
    cellml_source_metadata = (
        read(cellml_source_path) if cellml_source_path.exists() else []
    )
    cellml_authors_assessed = [
        row for row in cellml_source_metadata
        if row.get("author_status") in {"found", "no_authors"}
    ]
    jws = read(DATA / "jws/model_inventory.csv")
    jws_annotation_ids = {
        row["Model"].strip()
        for row in jws
        if row.get("Model", "").strip()
        and int(row.get("Directly annotated elements") or 0) > 0
    }
    jws_assessed_ids = {
        row["Model"].strip()
        for row in jws
        if row.get("Model", "").strip() and row.get("Download status") == "ok"
    }
    cellml_audit = read(DATA / "detailed_cellml/cellml_model_audit.csv")
    cellml_elements = read(DATA / "detailed_cellml/cellml_element_inventory.csv")
    cellml_annotation_ids = {
        row["Model ID"].strip()
        for row in cellml_elements
        if row.get("Model ID", "").strip()
        and row.get("Is directly annotated", "").casefold() == "true"
        and row.get("Element type", "").casefold() in {"component", "variable"}
    }
    cellml_assessed_ids = {
        row["Model ID"].strip()
        for row in cellml_audit
        if row.get("Model ID", "").strip() and row.get("Status") == "parsed"
    }
    jws_online_path = DATA / "jws/online_model_metadata.csv"
    jws_online = read(jws_online_path) if jws_online_path.exists() else []
    site_inventory_path = OUT / "biomodels_site_inventory.csv"
    site_inventory = read(site_inventory_path) if site_inventory_path.exists() else []
    created_dates_path = OUT / "bmdb_curated_created_dates.csv"
    created_dates = read(created_dates_path) if created_dates_path.exists() else []

    sources = [
        {
            "database": "JWS",
            "metadata": jws,
            "model_key": "Model",
            "author_rows": jws_online,
            "author_key": "author_list" if jws_online else None,
            "author_source": (
                "JWS SBML model creators; otherwise linked manuscript authors"
                if jws_online else "not available in the local JWS inventory"
            ),
            "parameters": read(DATA / "jws/parameters.csv"),
            "parameter_model_key": "Model",
            "unit_key": "Units",
            "unit_source": "data/jws/parameters.csv",
            "annotation_model_ids": jws_annotation_ids,
            "annotation_assessed_ids": jws_assessed_ids,
            "unit_assessed_ids": jws_assessed_ids,
            "annotation_source": "directly annotated JWS model elements",
        },
        {
            "database": "VCDB (VCell)",
            "metadata": vcell,
            "model_key": "model_id",
            "author_key": "authors",
            "author_source": (
                "Authors on linked VCell publications; not verified model creators"
            ),
            "parameters": read(vcell_dir / "parameters.csv"),
            "parameter_model_key": "Model",
            "unit_key": "Units",
            "unit_source": (
                "data/detailed_vcell/parameters.csv; assessed SBML models only"
            ),
            "annotation_model_ids": vcell_annotated_ids,
            "annotation_assessed_ids": vcell_assessed_ids,
            "unit_assessed_ids": vcell_assessed_ids,
            "annotation_source": (
                "Directly annotated SBML elements in data/detailed_vcell/annotated_elements.csv"
            ),
        },
        {
            "database": "BMDB curated",
            "metadata": curated,
            "model_key": "model_id",
            "author_key": "authors",
            "author_source": "data/curated/raw/models_metadata.csv authors",
            "parameters": read(DATA / "curated/raw/parameters_raw.csv"),
            "parameter_model_key": "model_id",
            "unit_key": "units",
            "unit_source": "data/curated/raw/parameters_raw.csv",
            "annotation_model_ids": curated_annotation_ids,
            "annotation_assessed_ids": curated_assessed_ids,
            "unit_assessed_ids": curated_assessed_ids,
            "annotation_source": "directly annotated curated BioModels elements",
        },
        {
            "database": "CellML (Physiome)",
            "metadata": physiome,
            "model_key": "model_id",
            "author_rows": cellml_authors_assessed,
            "author_key": "authors" if cellml_authors_assessed else None,
            "author_source": (
                "CellML source XML dc:creator metadata"
                if cellml_authors_assessed else
                "not extracted; run cellml_models/enrich_physiome_metadata.py"
            ),
            "parameters": read(DATA / "physiome/raw/parameters_raw.csv"),
            "parameter_model_key": "model_id",
            "unit_key": "units",
            "unit_source": "data/physiome/raw/parameters_raw.csv",
            "annotation_model_ids": cellml_annotation_ids,
            "annotation_assessed_ids": cellml_assessed_ids,
            "unit_assessed_ids": cellml_assessed_ids,
            "annotation_source": (
                "Directly annotated CellML components and variables in "
                "data/detailed_cellml/cellml_element_inventory.csv"
            ),
        },
    ]

    inventory_by_origin = {
        origin: [row for row in site_inventory if row.get("model_origin") == origin]
        for origin in ("curated", "uncurated", "autogenerated")
    }
    rows_out = []
    for source in sources:
        metadata = source["metadata"]
        model_ids = unique_ids(metadata, source["model_key"])
        total_models = len(model_ids)
        author_rows = source.get("author_rows", metadata)
        authors, models_with_authors = author_metrics(author_rows, source["author_key"])
        unit_models = models_with_units(
            source["parameters"], source["parameter_model_key"], source["unit_key"]
        )

        annotation_models = source["annotation_model_ids"] & model_ids
        assessed_annotation_models = source["annotation_assessed_ids"] & model_ids
        annotation_count = len(annotation_models)
        annotation_assessed = len(assessed_annotation_models | annotation_models)
        annotation_denominator = annotation_assessed

        if source["database"].startswith("CellML"):
            unit_models = {
                row.get("model_id", "").strip()
                for row in source["parameters"]
                if row.get("model_id", "").strip()
                and has_explicit_unit(row.get("units", ""))
            }
        unit_count = len(unit_models & model_ids)
        unit_assessment_count = (
            len((source["unit_assessed_ids"] | unit_models) & model_ids)
            if "unit_assessed_ids" in source else ""
        )

        origin = {
            "BMDB curated": "curated",
        }.get(source["database"])
        origin_rows = inventory_by_origin.get(origin, [])
        latest_submission = max(
            (row.get("site_submission_date", "") for row in origin_rows
             if row.get("site_submission_date", "")),
            default="",
        )
        if source["database"] == "VCDB (VCell)":
            latest_date = latest_vcell_saved_date(metadata)
            latest_date_basis = (
                "VCell savedDate (UTC; saved-date proxy, not verified creation date)"
                if latest_date else ""
            )
        elif source["database"] == "JWS" and jws_online:
            latest_date = max(
                (row.get("model_created_date", "") for row in jws_online
                 if row.get("model_created_date", "")),
                default="",
            )
            latest_date_basis = "SBML model dcterms:created" if latest_date else ""
        elif source["database"].startswith("CellML") and cellml_source_metadata:
            latest_date = max(
                (row.get("source_view_file_date", "") for row in cellml_source_metadata
                 if row.get("source_view_file_date", "")),
                default="",
            )
            latest_date_basis = (
                "PMR source-view file date (workspace revision)"
                if latest_date else ""
            )
        elif source["database"] == "BMDB curated":
            latest_date = max(
                (row.get("dcterms_created", "") for row in created_dates
                 if row.get("dcterms_created", "")),
                default="",
            )
            latest_date_basis = "SBML model dcterms:created" if latest_date else ""
        elif latest_submission:
            latest_date = latest_submission
            latest_date_basis = "BioModels site submissionDate"
        else:
            latest_date = ""
            latest_date_basis = ""

        dated_models = sum(bool(row.get("dcterms_created", "")) for row in created_dates)
        last_created = max(
            (row.get("dcterms_created", "") for row in created_dates
             if row.get("dcterms_created", "")),
            default="",
        )
        if source["database"] == "JWS" and jws_online:
            jws_dated_models = sum(bool(row.get("model_created_date", "")) for row in jws_online)
            jws_assessed = sum(row.get("sbml_fetch_status") == "ok" for row in jws_online)
            date_coverage = f"{jws_dated_models}/{jws_assessed}" if jws_assessed else ""
            last_created = max(
                (row.get("model_created_date", "") for row in jws_online
                 if row.get("model_created_date", "")),
                default="",
            )
        else:
            date_coverage = (
                f"{dated_models}/{len(created_dates)}"
                if source["database"] == "BMDB curated" and created_dates else ""
            )
            if source["database"] == "JWS":
                last_created = ""
        source_view_date_coverage = ""
        if source["database"].startswith("CellML") and cellml_source_metadata:
            dated_source_models = sum(
                bool(row.get("source_view_file_date"))
                for row in cellml_source_metadata
            )
            source_view_date_coverage = f"{dated_source_models}/{total_models}"
        rows_out.append({
            "database": source["database"],
            "models": total_models,
            "authors": authors,
            "models_with_author_metadata": models_with_authors,
            "author_source": source["author_source"],
            "models_with_annotations": annotation_count,
            "annotation_denominator": annotation_denominator,
            "models_with_annotations_pct": percentage(annotation_count, total_models),
            "annotation_pct_of_assessed_models": percentage(annotation_count, annotation_assessed),
            "annotation_assessment_coverage_pct": percentage(annotation_assessed, total_models),
            "annotation_source": source["annotation_source"],
            "models_with_units": unit_count,
            "models_with_units_pct": percentage(unit_count, total_models),
            "models_assessed_for_units": unit_assessment_count,
            "models_with_units_pct_of_assessed_models": percentage(
                unit_count, unit_assessment_count
            ),
            "unit_assessment_coverage_pct": percentage(
                unit_assessment_count, total_models
            ),
            "unit_source": source["unit_source"],
            "models_with_dcterms_created": date_coverage,
            "models_with_source_view_file_date": source_view_date_coverage,
            "last_dcterms_created": (
                last_created if source["database"] in {"BMDB curated", "JWS"} else ""
            ),
            "latest_model_date": latest_date,
            "latest_model_date_basis": latest_date_basis,
            "year_distribution": "see year_distributions.csv; date basis is shown per row",
        })

    for origin in ("uncurated", "autogenerated"):
        rows = inventory_by_origin[origin]
        model_ids = unique_ids(rows, "model_id")
        if not model_ids:
            continue
        dates = [row.get("site_submission_date", "") for row in rows
                 if row.get("site_submission_date", "")]
        rows_out.append({
            "database": f"BMDB {origin}",
            "models": len(model_ids),
            "authors": "",
            "models_with_author_metadata": "",
            "author_source": "not extracted for this origin",
            "models_with_annotations": "",
            "annotation_denominator": "",
            "models_with_annotations_pct": "",
            "annotation_pct_of_assessed_models": "",
            "annotation_assessment_coverage_pct": "",
            "annotation_source": "not extracted for this origin",
            "models_with_units": "",
            "models_with_units_pct": "",
            "models_assessed_for_units": "",
            "models_with_units_pct_of_assessed_models": "",
            "unit_assessment_coverage_pct": "",
            "unit_source": "not extracted for this origin",
            "models_with_dcterms_created": "",
            "last_dcterms_created": "",
            "latest_model_date": max(dates, default=""),
            "latest_model_date_basis": "BioModels site submissionDate" if dates else "",
            "year_distribution": "see year_distributions.csv; date basis is shown per row",
        })

    with (OUT / "database_counts.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file, fieldnames=OUTPUT_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows_out)
    print(f"Wrote {OUT / 'database_counts.csv'}")


if __name__ == "__main__":
    main()
