"""Extract author, publication-year, and source-view metadata for CellML files."""
from __future__ import annotations

import csv
import logging
import re
import threading
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path, PurePosixPath
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
INPUT = DATA / "physiome" / "raw" / "models_metadata.csv"
OUTPUT = DATA / "physiome" / "raw" / "cellml_source_metadata.csv"
BASE_URL = "https://models.physiomeproject.org"
WORKERS = 4
TIMEOUT = (15, 45)

OUTPUT_FIELDS = [
    "model_id",
    "workspace_id",
    "revision_id",
    "source_file",
    "relative_source_file",
    "authors",
    "author_source",
    "author_status",
    "author_source_url",
    "author_error",
    "publication_date",
    "publication_year",
    "publication_year_source",
    "publication_status",
    "publication_error",
    "source_view_file_date",
    "date_source",
    "date_status",
    "date_source_url",
    "date_error",
]

DC = "{http://purl.org/dc/elements/1.1/}"
DCTERMS = "{http://purl.org/dc/terms/}"
BQS = "{http://www.cellml.org/bqs/1.0#}"
RDF = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"
VCARD = "{http://www.w3.org/2001/vcard-rdf/3.0#}"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("physiome-metadata")
_thread_state = threading.local()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def session() -> requests.Session:
    if not hasattr(_thread_state, "session"):
        retry = Retry(
            total=3,
            connect=3,
            read=2,
            backoff_factor=0.4,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
        )
        client = requests.Session()
        client.mount("https://", HTTPAdapter(max_retries=retry))
        client.headers.update({"User-Agent": "PhysiomeMetadataResearch/1.0"})
        _thread_state.session = client
    return _thread_state.session


def relative_source_path(row: dict[str, str]) -> str:
    parts = PurePosixPath(row["source_file"]).parts
    archive_root = f"{row['workspace_id']}-{row['revision_id'][:12]}"
    if len(parts) < 2 or parts[0] != archive_root:
        raise ValueError(f"Unrecognized CellML archive path: {row['source_file']}")
    return PurePosixPath(*parts[1:]).as_posix()


def listing_url(workspace_id: str, revision_id: str, directory: str) -> str:
    path = f"/workspace/{quote(workspace_id, safe='')}/@@file/{quote(revision_id, safe='')}/"
    if directory != ".":
        path += f"{quote(directory, safe='/')}/"
    return f"{BASE_URL}{path}"


def fetch_file_dates(key, rows):
    workspace_id, revision_id, directory = key
    url = listing_url(workspace_id, revision_id, directory)
    try:
        response = session().get(url, timeout=TIMEOUT)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        table = soup.select_one("table.workspace-manifest")
        if table is None:
            raise ValueError(f"PMR file listing is missing its manifest table: {url}")
        dates = {}
        for tr in table.select("tbody tr"):
            cells = tr.find_all("td")
            if len(cells) >= 3:
                filename = cells[0].get_text(" ", strip=True)
                dates[filename] = cells[2].get_text(" ", strip=True)
        return {
            row["model_id"]: {
                "source_view_file_date": dates.get(PurePosixPath(row["_relative_source_file"]).name, ""),
                "date_status": (
                    "found"
                    if dates.get(PurePosixPath(row["_relative_source_file"]).name, "")
                    else "not_found"
                ),
                "date_source": "PMR workspace file listing date",
                "date_source_url": url,
                "date_error": "",
            }
            for row in rows
        }
    except (requests.RequestException, ValueError) as exc:
        log.warning("Could not read PMR file listing %s: %s", url, exc)
        return {
            row["model_id"]: {
                "source_view_file_date": "",
                "date_status": "error",
                "date_source": "PMR workspace file listing date",
                "date_source_url": url,
                "date_error": str(exc),
            }
            for row in rows
        }


def author_name(element: ET.Element) -> str:
    name = element.find(".//" + VCARD + "N")
    if name is not None:
        parts = [
            name.findtext(VCARD + field, default="").strip()
            for field in ("Family", "Given", "Other")
        ]
        return " ".join(part for part in parts if part)
    for field in ("FN", "ORG"):
        value = element.findtext(".//" + VCARD + field, default="").strip()
        if value:
            return " ".join(value.split())
    return " ".join(" ".join(element.itertext()).split())


def extract_authors(xml_bytes: bytes) -> list[str]:
    root = ET.fromstring(xml_bytes)
    authors = []
    seen = set()
    for creator in root.iter():
        if creator.tag not in {DC + "creator", DCTERMS + "creator"}:
            continue
        people = creator.findall(".//" + RDF + "li") or [creator]
        for person in people:
            name = author_name(person)
            key = name.casefold()
            if name and key not in seen:
                seen.add(key)
                authors.append(name)
    return authors


def extract_publication_date(xml_bytes: bytes) -> tuple[str, str]:
    root = ET.fromstring(xml_bytes)
    for article in root.iter(BQS + "JournalArticle"):
        for issued in article.iter(DCTERMS + "issued"):
            date_node = issued.find(DCTERMS + "W3CDTF")
            value = " ".join(
                " ".join(
                    date_node.itertext()
                    if date_node is not None
                    else issued.itertext()
                ).split()
            )
            match = re.fullmatch(
                r"(\d{4})(?:-\d{2}(?:-\d{2})?)?(?:T.*)?", value
            )
            if match:
                return value, match.group(1)
    return "", ""


def raw_file_url(row: dict[str, str]) -> str:
    path = quote(row["_relative_source_file"], safe="/")
    return (
        f"{BASE_URL}/workspace/{quote(row['workspace_id'], safe='')}"
        f"/@@rawfile/{quote(row['revision_id'], safe='')}/{path}"
    )


def fetch_source_metadata(row: dict[str, str]) -> dict[str, str]:
    url = raw_file_url(row)
    publication_source = "CellML source XML bqs:JournalArticle/dcterms:issued"
    try:
        response = session().get(url, timeout=TIMEOUT)
        response.raise_for_status()
        authors = extract_authors(response.content)
        publication_date, publication_year = extract_publication_date(response.content)
        return {
            "authors": "; ".join(authors),
            "author_source": "CellML source XML dc:creator metadata",
            "author_status": "found" if authors else "no_authors",
            "author_source_url": url,
            "author_error": "",
            "publication_date": publication_date,
            "publication_year": publication_year,
            "publication_year_source": publication_source,
            "publication_status": (
                "found" if publication_year else "no_publication_date"
            ),
            "publication_error": "",
        }
    except (requests.RequestException, ET.ParseError) as exc:
        log.warning("Could not read CellML source %s: %s", row["model_id"], exc)
        return {
            "authors": "",
            "author_source": "CellML source XML dc:creator metadata",
            "author_status": "error",
            "author_source_url": url,
            "author_error": str(exc),
            "publication_date": "",
            "publication_year": "",
            "publication_year_source": publication_source,
            "publication_status": "error",
            "publication_error": str(exc),
        }


def write_progress(records: dict[str, dict[str, str]]) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file, fieldnames=OUTPUT_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(records[key] for key in sorted(records))


def main() -> None:
    models = [
        row for row in read_csv(INPUT)
        if row.get("source_file") and row.get("workspace_id") and row.get("revision_id")
    ]
    if not models:
        raise ValueError(f"No file-backed CellML models found in {INPUT}")

    existing = read_csv(OUTPUT) if OUTPUT.exists() else []
    records = {row["model_id"]: row for row in existing if row.get("model_id")}
    listing_groups = defaultdict(list)
    source_models = []

    for model in models:
        relative_path = relative_source_path(model)
        model_id = model["model_id"]
        record = records.setdefault(model_id, {field: "" for field in OUTPUT_FIELDS})
        record.update({
            "model_id": model_id,
            "workspace_id": model["workspace_id"],
            "revision_id": model["revision_id"],
            "source_file": model["source_file"],
            "relative_source_file": relative_path,
        })
        model["_relative_source_file"] = relative_path
        if record.get("date_status") not in {"found", "not_found"}:
            parent = PurePosixPath(relative_path).parent.as_posix()
            listing_groups[(model["workspace_id"], model["revision_id"], parent)].append(model)
        if (
            record.get("author_status") not in {"found", "no_authors"}
            or record.get("publication_status")
            not in {"found", "no_publication_date"}
        ):
            source_models.append(model)

    if listing_groups:
        with ThreadPoolExecutor(max_workers=WORKERS) as executor:
            futures = {
                executor.submit(fetch_file_dates, key, rows): (key, rows)
                for key, rows in listing_groups.items()
            }
            for index, future in enumerate(as_completed(futures), start=1):
                for model_id, values in future.result().items():
                    records[model_id].update(values)
                if index % 25 == 0:
                    write_progress(records)
                    log.info("Read source-view dates for %d/%d file listings",
                             index, len(futures))
        write_progress(records)

    with ThreadPoolExecutor(max_workers=WORKERS) as executor:
        futures = {
            executor.submit(fetch_source_metadata, model): model["model_id"]
            for model in source_models
        }
        for index, future in enumerate(as_completed(futures), start=1):
            record = records[futures[future]]
            values = future.result()
            if (
                values["author_status"] == "error"
                and record.get("author_status") in {"found", "no_authors"}
            ):
                values = {
                    key: value for key, value in values.items()
                    if not key.startswith("author") and key != "authors"
                }
            record.update(values)
            if index % 50 == 0:
                write_progress(records)
                log.info("Read source metadata for %d/%d CellML files",
                         index, len(futures))
    write_progress(records)

    dated = sum(bool(row.get("source_view_file_date")) for row in records.values())
    with_authors = sum(bool(row.get("authors")) for row in records.values())
    with_publication_year = sum(
        bool(row.get("publication_year")) for row in records.values()
    )
    date_errors = sum(row.get("date_status") == "error" for row in records.values())
    source_errors = sum(
        row.get("publication_status") == "error" for row in records.values()
    )
    log.info("Wrote %d CellML file records to %s", len(records), OUTPUT)
    log.info("Source-view dates: %d found; listing errors: %d", dated, date_errors)
    log.info(
        "CellML source authors: %d files; publication years: %d; "
        "source errors: %d",
        with_authors, with_publication_year, source_errors,
    )


if __name__ == "__main__":
    main()
