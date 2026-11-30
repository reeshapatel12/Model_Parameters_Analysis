#!/usr/bin/env python3
"""Extract bibliographic metadata and model-level RDF from the live JWS catalog.

Run from the project root:
    python jws_models/extract_online_metadata.py
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import threading
import time
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from jws_config import HEADERS
from jws_sbml import harvest_xml


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "data" / "jws"
DEFAULT_BASE_URL = "https://jjj.biochem.sun.ac.za"
METADATA_FIELDS = [
    "model_id",
    "model_status",
    "model_created_date",
    "model_created_date_status",
    "model_created_date_source",
    "author_list",
    "author_source",
    "model_creator_list",
    "publication_author_list",
    "publication_year",
    "publication_title",
    "publication_journal",
    "publication_volume",
    "publication_issue",
    "publication_pages",
    "publication_ids",
    "has_publication",
    "model_level_annotation_terms",
    "model_level_annotation_count",
    "annotation_source",
    "manuscript_source_url",
    "model_page_url",
    "sbml_source_url",
    "manuscript_fetch_status",
    "sbml_fetch_status",
    "error",
]
_THREAD_LOCAL = threading.local()


def make_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update({
        "User-Agent": "Model-Parameters-Analysis/1.0 (JWS metadata extraction)"
    })
    return session


def thread_session() -> requests.Session:
    if not hasattr(_THREAD_LOCAL, "session"):
        _THREAD_LOCAL.session = make_session()
    return _THREAD_LOCAL.session


class RequestPacer:
    def __init__(self, delay):
        self.delay = delay
        self.lock = threading.Lock()
        self.next_request = 0.0

    def wait(self):
        if not self.delay:
            return
        with self.lock:
            wait = self.next_request - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self.next_request = time.monotonic() + self.delay


def request(session, url, pacer=None):
    if pacer:
        pacer.wait()
    response = session.get(url, timeout=(15, 90))
    response.raise_for_status()
    return response


def mirror_url(base_url, source_url):
    """Keep API links on the configured mirror, even if it returned HTTP links."""
    parsed = urlparse(source_url)
    return f"{base_url.rstrip('/')}{parsed.path}" + (
        f"?{parsed.query}" if parsed.query else ""
    )


def authors_text(authors):
    names = []
    for author in authors or []:
        name = " ".join(
            value.strip()
            for value in (author.get("given_name", ""), author.get("family_name", ""))
            if value and value.strip()
        )
        if name:
            names.append(name)
    return "; ".join(names)


def publication_ids(manuscript):
    identifiers = []
    for label, value in (
        ("PMID", manuscript.get("pm_id")),
        ("PMCID", f"PMC{manuscript['pmc_id']}" if manuscript.get("pmc_id") else ""),
        ("DOI", manuscript.get("doi")),
    ):
        if value:
            identifiers.append(f"{label}:{value}")
    return "; ".join(identifiers)


def model_annotation_terms(references):
    return "; ".join(
        ":".join(value for value in (
            reference.get("Qualifier", ""),
            reference.get("Database", ""),
            reference.get("Database ID", ""),
        ) if value)
        for reference in references
    )


def model_rdf_metadata(xml_bytes):
    root = ET.fromstring(xml_bytes)
    model = next((element for element in root if element.tag.endswith("model")), None)
    if model is None:
        raise ValueError("No SBML model element")
    annotation = next(
        (element for element in model if element.tag.endswith("annotation")), None
    )
    if annotation is None:
        return "", ""

    date_values = []
    creator_names = []
    date_namespaces = {
        "http://purl.org/dc/terms/",
        "http://purl.org/dc/elements/1.1/",
    }
    creator_namespaces = date_namespaces
    for element in annotation.iter():
        if element.tag.startswith("{"):
            namespace, local_name = element.tag[1:].split("}", 1)
        else:
            namespace, local_name = "", element.tag
        if namespace in date_namespaces and local_name == "created":
            value = " ".join(" ".join(element.itertext()).split())
            if not value:
                value = next(
                    (attribute for key, attribute in element.attrib.items()
                     if key.endswith("}resource")),
                    "",
                )
            if value:
                date_values.append(value)
        if namespace in creator_namespaces and local_name == "creator":
            items = [
                child_element for child_element in element.iter()
                if child_element is not element
                and child_element.tag.split("}")[-1].casefold() == "li"
            ] or [element]
            for item in items:
                fields = {}
                for child_element in item.iter():
                    child_name = child_element.tag.split("}")[-1].casefold()
                    text = " ".join(" ".join(child_element.itertext()).split())
                    if text:
                        fields.setdefault(child_name, text)
                given = next(
                    (fields[key] for key in ("given", "given-name", "givenname")
                     if fields.get(key)),
                    "",
                )
                family = next(
                    (fields[key] for key in ("family", "family-name", "familyname")
                     if fields.get(key)),
                    "",
                )
                name = " ".join(value for value in (given, family) if value)
                if not name:
                    name = next(
                        (fields[key] for key in ("fn", "name", "creator")
                         if fields.get(key)),
                        "",
                    )
                if name and name not in creator_names:
                    creator_names.append(name)

    return "; ".join(dict.fromkeys(date_values)), "; ".join(creator_names)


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


def fetch_manuscript(url, pacer):
    try:
        response = request(thread_session(), url, pacer)
        manuscript = response.json()
        if not isinstance(manuscript, dict):
            raise ValueError("JWS manuscript response was not a JSON object")
        return manuscript, "ok", ""
    except (requests.RequestException, ValueError) as exc:
        return {}, "error", f"{type(exc).__name__}: {str(exc)[:300]}"


def check_model_page_manuscript(base_url, model_id, pacer):
    model_page_url = f"{base_url.rstrip('/')}/models/{model_id}/"
    try:
        response = request(thread_session(), model_page_url, pacer)
    except requests.RequestException as exc:
        return "error", f"{type(exc).__name__}: {str(exc)[:300]}"

    soup = BeautifulSoup(response.text, "html.parser")
    panel = soup.select_one("#manuscript")
    if panel is None:
        return "error", "Model page did not contain a manuscript panel"
    if panel.select_one(".manuscript-container, .manuscript-title"):
        return "manuscript_present_but_api_failed", ""
    return "no_manuscript_link_page_confirmed", ""


def fetch_sbml(base_url, model_id, pacer):
    model_page_url = f"{base_url.rstrip('/')}/models/{model_id}/"
    sbml_url = f"{model_page_url}sbml/?download=1"
    try:
        response = request(thread_session(), sbml_url, pacer)
        tables, _ = harvest_xml(
            model_id,
            response.content,
            {},
            sbml_url=sbml_url,
            model_url=model_page_url,
        )
        created_date, model_creators = model_rdf_metadata(response.content)
        return (
            model_id,
            "ok",
            tables["Model References"],
            model_page_url,
            sbml_url,
            created_date,
            model_creators,
            "",
        )
    except (requests.RequestException, ValueError, ET.ParseError) as exc:
        error = f"{type(exc).__name__}: {str(exc)[:300]}"
        return model_id, "error", [], model_page_url, sbml_url, "", "", error


def extract(base_url, output_dir, delay, max_models, workers):
    session = make_session()
    catalog_url = f"{base_url.rstrip('/')}/rest/models/?format=json"
    response = request(session, catalog_url)
    entries = response.json()
    if not isinstance(entries, list):
        raise ValueError("JWS REST catalog response was not a JSON list")

    models = {}
    for entry in entries:
        slug = str(entry.get("slug", "")).strip()
        if not slug:
            continue
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", slug):
            raise ValueError(f"Unexpected JWS model slug: {slug!r}")
        models.setdefault(slug, entry)
    model_ids = sorted(models)
    if max_models:
        model_ids = model_ids[:max_models]

    pacer = RequestPacer(delay)
    manuscript_urls = sorted({
        mirror_url(base_url, entry["manuscript"])
        for model_id in model_ids
        if (entry := models[model_id]).get("manuscript")
    })
    manuscript_cache = {}
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(fetch_manuscript, url, pacer): url
            for url in manuscript_urls
        }
        for number, future in enumerate(as_completed(futures), start=1):
            url = futures[future]
            manuscript_cache[url] = future.result()
            if number % 25 == 0 or number == len(futures):
                print(
                    f"Fetched {number}/{len(futures)} unique JWS manuscript records",
                    flush=True,
                )

    failed_manuscript_models = [
        model_id for model_id in model_ids
        if models[model_id].get("manuscript")
        and manuscript_cache[mirror_url(base_url, models[model_id]["manuscript"])][1] == "error"
    ]
    page_manuscript_checks = {}
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(check_model_page_manuscript, base_url, model_id, pacer): model_id
            for model_id in failed_manuscript_models
        }
        for future in as_completed(futures):
            page_manuscript_checks[futures[future]] = future.result()

    sbml_results = {}
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(fetch_sbml, base_url, model_id, pacer): model_id
            for model_id in model_ids
        }
        for number, future in enumerate(as_completed(futures), start=1):
            model_id = futures[future]
            sbml_results[model_id] = future.result()
            if number % 25 == 0 or number == len(futures):
                print(
                    f"Downloaded and parsed {number}/{len(futures)} JWS SBML files",
                    flush=True,
                )

    metadata_rows = []
    reference_rows = []
    for model_id in model_ids:
        entry = models[model_id]
        manuscript_url = mirror_url(base_url, entry["manuscript"]) if entry.get("manuscript") else ""
        if manuscript_url:
            manuscript, manuscript_status, manuscript_error = manuscript_cache[manuscript_url]
            if manuscript_status == "error":
                page_status, page_error = page_manuscript_checks[model_id]
                if page_status == "no_manuscript_link_page_confirmed":
                    manuscript, manuscript_status, manuscript_error = {}, page_status, ""
                elif page_error:
                    manuscript_error = f"{manuscript_error}; model page: {page_error}"
        else:
            manuscript, manuscript_status, manuscript_error = {}, "no_manuscript_link", ""
        (
            _,
            sbml_status,
            references,
            model_page_url,
            sbml_url,
            created_date,
            model_creators,
            sbml_error,
        ) = sbml_results[model_id]
        reference_rows.extend(references)
        errors = []
        if manuscript_error:
            errors.append(f"manuscript: {manuscript_error}")
        if sbml_error:
            errors.append(f"SBML: {sbml_error}")
        title = manuscript.get("title", "")
        journal = manuscript.get("journal", "")
        publication_author_list = authors_text(manuscript.get("authors", []))
        author_list = model_creators or publication_author_list
        author_source = (
            "SBML model dcterms:creator"
            if model_creators else
            "JWS linked manuscript authors; not model-uploader metadata"
            if publication_author_list else ""
        )
        metadata_rows.append({
            "model_id": model_id,
            "model_status": entry.get("status", ""),
            "model_created_date": created_date,
            "model_created_date_status": (
                "found_in_SBML_model_annotation"
                if created_date else
                "not_present_in_catalog_or_SBML" if sbml_status == "ok" else
                "SBML_fetch_failed"
            ),
            "model_created_date_source": "SBML model dcterms:created" if created_date else "",
            "author_list": author_list,
            "author_source": author_source,
            "model_creator_list": model_creators,
            "publication_author_list": publication_author_list,
            "publication_year": manuscript.get("year", ""),
            "publication_title": title,
            "publication_journal": journal,
            "publication_volume": manuscript.get("journal_volume", ""),
            "publication_issue": manuscript.get("journal_issue", ""),
            "publication_pages": "-".join(
                str(manuscript[key])
                for key in ("journal_first_page", "journal_last_page")
                if manuscript.get(key) not in (None, "")
            ),
            "publication_ids": publication_ids(manuscript),
            "has_publication": bool(
                title or journal or manuscript.get("doi") or manuscript.get("pm_id")
            ),
            "model_level_annotation_terms": model_annotation_terms(references),
            "model_level_annotation_count": len(references),
            "annotation_source": "Direct model-level RDF annotations in downloaded SBML",
            "manuscript_source_url": manuscript_url,
            "model_page_url": model_page_url,
            "sbml_source_url": sbml_url,
            "manuscript_fetch_status": manuscript_status,
            "sbml_fetch_status": sbml_status,
            "error": " | ".join(errors),
        })

    output_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = output_dir / "online_model_metadata.csv"
    references_path = output_dir / "model_references.csv"
    write_csv(metadata_path, METADATA_FIELDS, metadata_rows)
    write_csv(references_path, HEADERS["Model References"], reference_rows)

    successful_manuscript_urls = {
        url for url, (_, status, _) in manuscript_cache.items() if status == "ok"
    }
    successful_sbml = sum(row[1] == "ok" for row in sbml_results.values())
    failed_models = sum(bool(row["error"]) for row in metadata_rows)
    complete = len(model_ids) == len(models) and failed_models == 0
    audit = {
        "status": "complete" if complete else "incomplete",
        "extraction_time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "catalog_source": catalog_url,
        "catalog_rows_returned": len(entries),
        "unique_live_models": len(models),
        "duplicate_catalog_rows_removed": len(entries) - len(models),
        "models_attempted": len(model_ids),
        "models_with_errors": failed_models,
        "models_with_manuscript_record": sum(
            row["manuscript_fetch_status"] == "ok" for row in metadata_rows
        ),
        "models_with_no_manuscript_link": sum(
            row["manuscript_fetch_status"] == "no_manuscript_link_page_confirmed"
            for row in metadata_rows
        ),
        "models_with_publication_metadata": sum(
            row["has_publication"] for row in metadata_rows
        ),
        "unique_manuscript_records_fetched": len(successful_manuscript_urls),
        "models_with_sbml_parsed": successful_sbml,
        "model_level_rdf_reference_rows": len(reference_rows),
        "models_with_model_creation_date": sum(
            bool(row["model_created_date"]) for row in metadata_rows
        ),
        "models_with_sbml_model_creators": sum(
            bool(row["model_creator_list"]) for row in metadata_rows
        ),
        "model_creation_date": (
            "Read from dcterms:created on the SBML model when present. "
            "No separate model upload date is exposed by the JWS API; "
            "publication_year is recorded separately."
        ),
        "author_interpretation": (
            "Names are authors of the manuscript linked to the JWS model, "
            "not a verified list of model uploaders."
        ),
        "model_metadata_file": metadata_path.name,
        "model_references_file": references_path.name,
        "partial_run_requested": bool(max_models),
        "request_delay_seconds": delay,
        "worker_count": workers,
    }
    (output_dir / "online_metadata_extraction_audit.json").write_text(
        json.dumps(audit, indent=2), encoding="utf-8"
    )
    print(
        f"Wrote {len(metadata_rows)} online metadata rows and "
        f"{len(reference_rows)} model-level RDF rows to {output_dir}"
    )
    return 0 if complete else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="JWS mirror base URL")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output folder")
    parser.add_argument("--delay", type=float, default=0.25, help="Minimum seconds between request starts")
    parser.add_argument("--max-models", type=int, default=0, help="Test subset only")
    parser.add_argument("--workers", type=int, default=4, help="Concurrent source requests")
    args = parser.parse_args()
    if args.delay < 0:
        parser.error("--delay must be zero or greater")
    if args.max_models < 0:
        parser.error("--max-models must be zero or greater")
    if args.workers < 1:
        parser.error("--workers must be at least one")
    try:
        return extract(args.base_url, args.out, args.delay, args.max_models, args.workers)
    except (requests.RequestException, ValueError, KeyError) as exc:
        print(f"JWS metadata extraction failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
