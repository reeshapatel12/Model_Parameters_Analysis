#!/usr/bin/env python3
"""Extract detailed SBML elements and annotations for selected public VCell models."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import sys
import time
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
VCELL_SCRIPTS = ROOT / "vcell_models"
JWS_SCRIPTS = ROOT / "jws_models"
for scripts_path in (str(VCELL_SCRIPTS), str(JWS_SCRIPTS)):
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)

import extract_vcell_params as vcell  # noqa: E402
from jws_sbml import harvest_xml  # noqa: E402
from vcell_detail_config import (  # noqa: E402
    AUDIT_HEADERS,
    CACHE_DIR,
    MODEL_METADATA_HEADERS,
    OUTPUT_DIR,
    PUBLICATION_HEADERS,
    SBML_HEADERS,
    WORKBOOK_NAME,
)
from vcell_detail_export import write_outputs  # noqa: E402

LOG = logging.getLogger("vcell-detailed-extractor")
MODEL_API_URL = f"{vcell.API}/biomodel/{{model_id}}"
SBML_URL = f"{vcell.API}/biomodel/{{model_id}}/biomodel.sbml"
MODEL_DETAIL_FIELDS = (
    "name", "ownerName", "ownerKey", "privacy", "savedDate",
    "branchID", "modelKey", "annot",
)


def _metadata_row(model_id: str, item: dict[str, Any], detail: dict[str, Any],
                  model_name: str) -> dict[str, Any]:
    row = vcell.metadata_row(model_id, item, detail, model_name)
    row.update({
        "model_api_url": MODEL_API_URL.format(model_id=model_id),
        "model_page_url": "",
        "sbml_source_url": SBML_URL.format(model_id=model_id),
    })
    return row


def _publication_rows(model_id: str, item: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    seen = set()
    for publication in item.get("publications", []):
        row = {"model_id": model_id, **publication}
        key = tuple(str(row.get(field) or "") for field in PUBLICATION_HEADERS)
        if key in seen:
            continue
        seen.add(key)
        rows.append(row)
    return rows


def _inventory_row(model_id: str, metadata: dict[str, Any], status: str,
                   stats: dict[str, Any], sha256: str, error: str,
                   sbml_url: str, model_url: str) -> list[Any]:
    return [
        model_id, metadata.get("organism") or "", "", "", "",
        status, stats.get("Directly annotated elements", 0),
        stats.get("Annotated species", 0), stats.get("Total species", 0),
        stats.get("Annotated reactions", 0), stats.get("Total reactions", 0),
        stats.get("Total compartments", 0),
        stats.get("Annotated compartments", 0),
        stats.get("Total parameters", 0), stats.get("Direct RDF links", 0),
        sha256, error, sbml_url, model_url,
    ]


def _empty_stats() -> Counter:
    return Counter({
        "Directly annotated elements": 0,
        "Annotated species": 0,
        "Total species": 0,
        "Annotated reactions": 0,
        "Total reactions": 0,
        "Total compartments": 0,
        "Annotated compartments": 0,
        "Total parameters": 0,
        "Direct RDF links": 0,
    })


def _read_dict_rows(path: Path, expected_headers: list[str]) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != expected_headers:
            raise ValueError(f"Unexpected columns in {path}")
        return list(reader)


def _read_table(name: str, headers: list[str]) -> list[list[str]]:
    path = OUTPUT_DIR / f"{name.lower().replace(' ', '_')}.csv"
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle)
        actual_headers = next(reader, None)
        if actual_headers != headers:
            raise ValueError(f"Unexpected columns in {path}")
        return list(reader)


def _retryable_audit_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    network_errors = (
        "RetryError", "ConnectionError", "ConnectTimeoutError",
        "ReadTimeoutError", "Timeout", "HTTPError",
    )
    return [
        row for row in rows
        if row.get("Status") == "ERROR"
        and any(marker in row.get("Error", "") for marker in network_errors)
    ]


def _item_from_saved_metadata(
    metadata: dict[str, str], publications: list[dict[str, str]],
) -> dict[str, Any]:
    def saved_value(value: str) -> str | None:
        return value if value != "" else None

    privacy = saved_value(metadata.get("privacy", ""))
    listing = {
        "name": metadata.get("model_name", ""),
        "ownerName": saved_value(metadata.get("owner_name", "")),
        "ownerKey": saved_value(metadata.get("owner_key", "")),
        "privacy": privacy,
        "savedDate": saved_value(metadata.get("saved_date", "")),
        "branchID": saved_value(metadata.get("branch_id", "")),
        "modelKey": saved_value(metadata.get("model_key", "")),
        "annot": metadata.get("annotation", ""),
    }
    return {
        "listing": listing,
        "collections": set(filter(None, metadata.get("model_collection", "").split("; "))),
        "publications": [
            {key: value for key, value in row.items() if key != "model_id"}
            for row in publications
        ],
    }


def _model_id_index(table_name: str) -> int:
    return 1 if table_name == "Annotated Elements" else 0


def _retry_failed_from_audit(delay: float) -> int:
    audit_path = OUTPUT_DIR / "model_audit.csv"
    audit_rows = _read_dict_rows(audit_path, AUDIT_HEADERS)
    retry_rows = _retryable_audit_rows(audit_rows)
    non_retryable_errors = [
        row for row in audit_rows
        if row.get("Status") == "ERROR" and row not in retry_rows
    ]
    if non_retryable_errors:
        LOG.warning(
            "Skipping %d audit ERROR rows without a recognized connection error",
            len(non_retryable_errors),
        )
    if not retry_rows:
        LOG.info("No connection-failed models in the existing audit need retrying")
        return 0

    retry_ids = {row["Model ID"] for row in retry_rows}
    metadata_rows = _read_dict_rows(
        OUTPUT_DIR / "model_metadata.csv", MODEL_METADATA_HEADERS
    )
    metadata_by_id = {row["model_id"]: row for row in metadata_rows}
    missing_metadata = retry_ids - metadata_by_id.keys()
    if missing_metadata:
        raise ValueError(
            "Cannot retry audit models without saved metadata: "
            + ", ".join(sorted(missing_metadata))
        )

    publication_rows = _read_dict_rows(
        OUTPUT_DIR / "linked_publications.csv", PUBLICATION_HEADERS
    )
    publications_by_id: dict[str, list[dict[str, str]]] = {}
    for row in publication_rows:
        publications_by_id.setdefault(row["model_id"], []).append(row)

    LOG.info(
        "Retrying %d connection-failed model IDs from model_audit.csv only",
        len(retry_ids),
    )
    tables: dict[str, list[Any]] = {
        name: _read_table(name, headers)
        for name, headers in SBML_HEADERS.items()
    }
    tables["Model Metadata"] = metadata_rows
    tables["Linked Publications"] = publication_rows
    tables["Model Audit"] = audit_rows
    retry_tables: dict[str, list[Any]] = {
        **{name: [] for name in SBML_HEADERS},
        "Model Metadata": [],
        "Linked Publications": [],
        "Model Audit": [],
    }

    for index, model_id in enumerate(sorted(retry_ids), start=1):
        item = _item_from_saved_metadata(
            metadata_by_id[model_id], publications_by_id.get(model_id, [])
        )
        LOG.info("[%d/%d] Retrying VCell model %s", index, len(retry_ids), model_id)
        audit = _process_model(model_id, item, retry_tables)
        retry_tables["Model Audit"].append(audit)
        if index < len(retry_ids):
            time.sleep(delay)

    for name in SBML_HEADERS:
        model_index = _model_id_index(name)
        tables[name] = [
            row for row in tables[name] if row[model_index] not in retry_ids
        ] + retry_tables[name]
        tables[name].sort(
            key=lambda row: (
                row[model_index],
                *(str(value or "") for value in row[1:]),
            )
        )
    for name, key in (
        ("Model Metadata", "model_id"),
        ("Linked Publications", "model_id"),
        ("Model Audit", "Model ID"),
    ):
        tables[name] = [
            row for row in tables[name] if row[key] not in retry_ids
        ] + retry_tables[name]

    tables["Model Metadata"].sort(key=lambda row: row["model_id"])
    tables["Linked Publications"].sort(
        key=lambda row: (row["model_id"], row.get("publication_id") or "")
    )
    tables["Model Audit"].sort(key=lambda row: row["Model ID"])
    tables["Annotated Elements"].sort(
        key=lambda row: (row[1], row[2], row[3])
    )
    for number, row in enumerate(tables["Annotated Elements"], start=1):
        row[0] = number

    status_counts = Counter(row["Status"] for row in tables["Model Audit"])
    complete_statuses = {"ok", "SKIPPED_NON_PUBLIC"}
    complete = all(
        row["Status"] in complete_statuses for row in tables["Model Audit"]
    )
    report_path = OUTPUT_DIR / "extraction_readme.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report.update({
        "Status": (
            "COMPLETE (all selected public VCell models attempted)"
            if complete else "INCOMPLETE (see Model Audit and Model Inventory)"
        ),
        "Extraction time UTC": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "Models attempted": len(tables["Model Audit"]),
        "Models retried in this run": len(retry_ids),
        "Retry scope": "Only prior Model Audit ERROR rows with connection-related errors.",
        "Status counts": dict(sorted(status_counts.items())),
        "Directly annotated elements": len(tables["Annotated Elements"]),
        "Annotation links": len(tables["Annotation Links"]),
        "Model-level RDF references": len(tables["Model References"]),
        "Models with publication links": len({
            row["model_id"] for row in tables["Linked Publications"]
        }),
    })
    workbook = write_outputs(tables, report, tables["Model Audit"])
    LOG.info("Updated VCell outputs after retry: %s", workbook)
    LOG.info("%s", report["Status"])
    return 0 if complete else 2


def _process_model(model_id: str, item: dict[str, Any],
                   tables: dict[str, list[Any]]) -> dict[str, Any]:
    api_url = MODEL_API_URL.format(model_id=model_id)
    model_url = api_url
    sbml_url = SBML_URL.format(model_id=model_id)
    collections = "; ".join(sorted(item.get("collections", [])))
    stats = _empty_stats()
    error = ""
    digest = ""
    status = "ERROR"
    model_name = ""
    organism = None
    detail: dict[str, Any] = {}
    detail_error = ""
    listing = item.get("listing", {})
    tables["Linked Publications"].extend(_publication_rows(model_id, item))

    try:
        if all(
            field in listing and listing[field] is not None
            for field in MODEL_DETAIL_FIELDS
        ):
            detail = dict(listing)
        else:
            try:
                detail = vcell.request_json(f"/biomodel/{model_id}")
            except Exception as exc:
                detail = dict(listing)
                detail_error = (
                    f"Model detail API {api_url} failed: "
                    f"{type(exc).__name__}: {str(exc)[:300]}"
                )
                LOG.warning(
                    "VCell model %s detail request failed; using listing metadata: %s",
                    model_id, detail_error,
                )

        model_name = str(
            detail.get("name") or listing.get("name") or ""
        )
        tables["Model Metadata"].append(
            _metadata_row(model_id, item, detail, model_name)
        )

        privacy = detail.get("privacy")
        if privacy is None:
            privacy = listing.get("privacy")
        if privacy is not None and int(privacy) != 0:
            status = "SKIPPED_NON_PUBLIC"
            error = f"Model privacy is {privacy}; public SBML was not downloaded."
            if detail_error:
                error = f"{detail_error}; {error}"
        else:
            cache_path = CACHE_DIR / f"{model_id}.sbml"
            if cache_path.exists():
                sbml_bytes = cache_path.read_bytes()
            else:
                response = vcell.session.get(sbml_url, timeout=vcell.TIMEOUT)
                response.raise_for_status()
                sbml_bytes = response.content
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_bytes(sbml_bytes)
            sbml_text = sbml_bytes.decode("utf-8", errors="replace")
            organism = vcell.get_model_organism(detail, sbml_text)
            digest = hashlib.sha256(sbml_bytes).hexdigest()
            context = {
                **detail,
                "publications": item.get("publications", []),
                "name": model_name,
            }
            extracted, stats = harvest_xml(
                model_id, sbml_bytes, context,
                sbml_url=sbml_url, model_url=model_url,
            )
            for name, rows in extracted.items():
                tables[name].extend(rows)
            status = "PARTIAL" if detail_error else "ok"
            error = detail_error
    except Exception as exc:
        sbml_error = f"{type(exc).__name__}: {str(exc)[:300]}"
        error = "; ".join(filter(None, (detail_error, sbml_error)))
        LOG.warning("VCell model %s failed: %s", model_id, error)

    if not organism and detail:
        organism = vcell.get_model_organism(detail, "")
    tables["Model Inventory"].append(_inventory_row(
        model_id, {"organism": organism}, status, stats, digest, error,
        sbml_url, model_url,
    ))
    audit = {
        "Model ID": model_id,
        "Model name": model_name,
        "Collections": collections,
        "Status": status,
        "Directly annotated elements": stats["Directly annotated elements"],
        "Annotation links": stats["Direct RDF links"],
        "SBML SHA256": digest,
        "Model API URL": api_url,
        "SBML source URL": sbml_url,
        "Error": error,
    }
    return audit


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delay", type=float, default=0.1,
                        help="Pause between VCell model requests")
    parser.add_argument("--max-models", type=int, default=0,
                        help="Extract a subset; subset output is marked incomplete")
    parser.add_argument(
        "--retry-failed", action="store_true",
        help="Retry only connection-failed IDs in the existing model audit",
    )
    args = parser.parse_args()
    if args.delay < 0:
        parser.error("--delay must be non-negative")
    if args.max_models < 0:
        parser.error("--max-models must be non-negative")
    if args.retry_failed and args.max_models:
        parser.error("--retry-failed cannot be combined with --max-models")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.retry_failed:
        return _retry_failed_from_audit(args.delay)

    models = vcell.collect_target_models()
    selected_count = len(models)
    if args.max_models:
        models = dict(sorted(models.items())[:args.max_models])
    LOG.info("Selected %d unique models from requested VCell collections",
             selected_count)

    tables: dict[str, list[Any]] = {
        **{name: [] for name in SBML_HEADERS},
        "Model Metadata": [],
        "Linked Publications": [],
        "Model Audit": [],
    }
    audit_rows = []
    for index, (model_id, item) in enumerate(sorted(models.items()), start=1):
        LOG.info("[%d/%d] Processing VCell model %s", index, len(models), model_id)
        audit = _process_model(model_id, item, tables)
        audit_rows.append(audit)
        tables["Model Audit"].append(audit)
        if index < len(models):
            time.sleep(args.delay)

    tables["Model Inventory"].sort(key=lambda row: row[0])
    tables["Annotated Elements"].sort(
        key=lambda row: (row[1], row[2], row[3])
    )
    for number, row in enumerate(tables["Annotated Elements"], start=1):
        row[0] = number
    tables["Model Metadata"].sort(key=lambda row: row["model_id"])
    tables["Linked Publications"].sort(
        key=lambda row: (row["model_id"], row.get("publication_id") or "")
    )

    status_counts = Counter(row["Status"] for row in audit_rows)
    complete_statuses = {"ok", "SKIPPED_NON_PUBLIC"}
    complete = (
        not args.max_models and len(models) == selected_count
        and all(row["Status"] in complete_statuses for row in audit_rows)
    )
    report = {
        "Status": (
            "COMPLETE (all selected public VCell models attempted)"
            if complete else "INCOMPLETE (see Model Audit and Model Inventory)"
        ),
        "Extraction time UTC": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "Source": vcell.API,
        "Selection": (
            "Union of publication-linked models with data, education models, "
            "and models owned by CMC, CompCell, or ModelBrick."
        ),
        "Models selected": selected_count,
        "Models attempted": len(models),
        "Status counts": dict(sorted(status_counts.items())),
        "Models with publication links": sum(
            bool(item.get("publications")) for item in models.values()
        ),
        "Directly annotated elements": len(tables["Annotated Elements"]),
        "Annotation links": len(tables["Annotation Links"]),
        "Model-level RDF references": len(tables["Model References"]),
        "Scope": "Public models returned by the requested VCell API filters; overlapping collections are deduplicated.",
        "What counts": "Direct SBML RDF resource links under biological/model/DC qualifiers; SBO terms alone are recorded separately.",
        "Output directory": str(OUTPUT_DIR),
        "Workbook": WORKBOOK_NAME,
        "Model audit": "model_audit.csv and model_audit.json record each selected model's outcome.",
        "SBML cache": str(CACHE_DIR),
        "Subset requested": bool(args.max_models),
    }
    workbook = write_outputs(tables, report, audit_rows)
    LOG.info("Wrote detailed VCell tables and workbook: %s", workbook)
    LOG.info("%s", report["Status"])
    return 0 if complete else 2


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    sys.exit(main())
