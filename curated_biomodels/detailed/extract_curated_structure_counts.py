#!/usr/bin/env python3
"""Extract complete species and reaction counts for curated BioModels."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from collections import Counter

from detailed_archive import (
    archive_url,
    cellml_documents,
    fetch_archive,
    model_page_url,
    new_session,
    sbml_documents,
)
from detailed_catalog import curated_models
from detailed_config import CACHE_DIR, OUTPUT_DIR
from jws_sbml import harvest_xml


INVENTORY = OUTPUT_DIR / "model_inventory.csv"
OUTPUT = OUTPUT_DIR / "model_structure_counts.csv"
FIELDS = [
    "Model",
    "Total species",
    "Total reactions",
    "Total compartments",
    "Download status",
    "Compartment status",
    "SBML files parsed",
    "Error",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def write_counts(rows: dict[str, dict[str, str]]) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".csv.tmp")
    with temporary.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows[model_id] for model_id in sorted(rows))
    temporary.replace(OUTPUT)


def count_model_documents(
    model_id: str,
    metadata: dict,
    documents: list[tuple[str, bytes]],
) -> tuple[dict[str, int], list[str], list[str]]:
    totals = Counter({
        "Total species": 0,
        "Total reactions": 0,
        "Total compartments": 0,
    })
    parsed_files = []
    errors = []
    for member, xml_bytes in documents:
        try:
            _, stats = harvest_xml(
                model_id,
                xml_bytes,
                metadata,
                sbml_url=archive_url(model_id),
                model_url=model_page_url(model_id),
            )
            totals["Total species"] += stats["Total species"]
            totals["Total reactions"] += stats["Total reactions"]
            totals["Total compartments"] += stats["Total compartments"]
            parsed_files.append(member)
        except Exception as exc:
            errors.append(f"{member}: {type(exc).__name__}: {str(exc)[:300]}")
    return dict(totals), parsed_files, errors


def extract_model_counts(session, model_id: str, metadata: dict, delay: float) -> dict[str, str]:
    result = {
        "Model": model_id,
        "Total species": "",
        "Total reactions": "",
        "Total compartments": "",
        "Download status": "ERROR",
        "Compartment status": "ERROR",
        "SBML files parsed": "",
        "Error": "",
    }
    try:
        archive = fetch_archive(session, model_id, CACHE_DIR, delay)
        documents, errors = sbml_documents(archive)
        if not documents:
            result["Download status"] = "CELLML" if cellml_documents(archive) else "NO_SBML"
            result["Compartment status"] = result["Download status"]
            result["Error"] = "; ".join(errors)
            return result

        totals, parsed_files, parse_errors = count_model_documents(
            model_id, metadata, documents
        )
        errors.extend(parse_errors)

        result["SBML files parsed"] = "; ".join(parsed_files)
        if parsed_files:
            result["Total species"] = str(totals["Total species"])
            result["Total reactions"] = str(totals["Total reactions"])
            result["Total compartments"] = str(totals["Total compartments"])
            result["Download status"] = "PARTIAL" if errors else "ok"
            result["Compartment status"] = result["Download status"]
        result["Error"] = "; ".join(errors)
    except Exception as exc:
        result["Error"] = f"{type(exc).__name__}: {str(exc)[:400]}"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delay", type=float, default=0.15,
                        help="Pause between BioModels archive requests")
    args = parser.parse_args()

    inventory = read_csv(INVENTORY)
    inventory_status = {row["Model"]: row["Download status"] for row in inventory}
    models = curated_models()
    model_ids = {model_id for model_id, _ in models}
    if model_ids != set(inventory_status):
        raise ValueError("Curated catalog IDs do not match the detailed model inventory")

    results = {
        row["Model"]: row
        for row in read_csv(OUTPUT)
    } if OUTPUT.exists() else {}
    session = new_session()
    processed = 0

    for model_id, metadata in models:
        previous = results.get(model_id)
        if (
            previous
            and previous["Download status"] == "ok"
            and all(
                (previous.get(field) or "").isdigit()
                for field in ("Total species", "Total reactions", "Total compartments")
            )
        ):
            continue
        if inventory_status[model_id] in {"NO_SBML", "CELLML"}:
            results[model_id] = {
                "Model": model_id,
                "Total species": "",
                "Total reactions": "",
                "Total compartments": "",
                "Download status": inventory_status[model_id],
                "Compartment status": "not assessed",
                "SBML files parsed": "",
                "Error": "",
            }
        else:
            extracted = extract_model_counts(
                session, model_id, metadata, args.delay
            )
            previous_has_structure_counts = (
                previous
                and previous.get("Download status") in {"ok", "PARTIAL"}
                and all(
                    (previous.get(field) or "").isdigit()
                    for field in ("Total species", "Total reactions")
                )
            )
            if extracted["Download status"] == "ERROR" and previous_has_structure_counts:
                extracted["Total species"] = previous["Total species"]
                extracted["Total reactions"] = previous["Total reactions"]
                extracted["Download status"] = previous["Download status"]
                extracted["SBML files parsed"] = previous.get("SBML files parsed", "")
                extracted["Error"] = (
                    "Compartment extraction failed; previous species and reaction "
                    f"counts retained. {extracted['Error']}"
                )
            results[model_id] = extracted
            processed += 1
            if processed % 25 == 0:
                write_counts(results)
                print(f"Processed {processed} model archives", flush=True)

    write_counts(results)
    status_counts = Counter(row["Download status"] for row in results.values())
    print(f"Wrote {OUTPUT} ({len(results)} models; statuses: {dict(status_counts)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
