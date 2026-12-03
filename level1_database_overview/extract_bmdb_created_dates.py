"""Extract curated BioModels dcterms:created dates from the current release."""
import csv
from html.parser import HTMLParser
from io import BytesIO
import re
import tarfile
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urljoin

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
METADATA = ROOT / "data" / "curated" / "raw" / "models_metadata.csv"
SITE_INVENTORY = ROOT / "data" / "level1" / "biomodels_site_inventory.csv"
OUT = ROOT / "data" / "level1" / "bmdb_curated_created_dates.csv"
RELEASE_INDEX = "https://ftp.ebi.ac.uk/pub/databases/biomodels/releases/latest/"
ARCHIVE_RE = re.compile(r"BioModels_Database-r(\d+)_pub-sbml_files\.tar\.bz2$")
MODEL_ID_RE = re.compile(r"(?<![A-Z0-9])(BIOMD\d{10})(?!\d)", re.IGNORECASE)
HEADERS = {"User-Agent": "ModelParametersAnalysis/1.0"}
REQUEST_PAUSE_SECONDS = 1
OUTPUT_FIELDS = [
    "model_id",
    "model_name",
    "site_submission_date",
    "dcterms_created",
    "date_source",
    "xml_file",
    "archive_file",
    "model_archive_url",
    "status",
]


class HrefParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.extend(value for key, value in attrs if key == "href" and value)


def current_archive_url(session):
    response = session.get(RELEASE_INDEX, timeout=60)
    response.raise_for_status()
    parser = HrefParser()
    parser.feed(response.text)
    archives = []
    for href in parser.hrefs:
        filename = href.rsplit("/", 1)[-1]
        match = ARCHIVE_RE.fullmatch(filename)
        if match:
            archives.append((int(match.group(1)), urljoin(RELEASE_INDEX, href), filename))
    if not archives:
        raise RuntimeError(f"No public BioModels SBML release archive found at {RELEASE_INDEX}")
    _, archive_url, archive_name = max(archives)
    return archive_url, archive_name


def created_from_xml(content):
    root = ET.fromstring(content)
    model = next(
        (element for element in root if element.tag.rsplit("}", 1)[-1] == "model"),
        None,
    )
    if model is None:
        return ""
    annotation = next(
        (element for element in model if element.tag.rsplit("}", 1)[-1] == "annotation"),
        None,
    )
    if annotation is None:
        return ""

    date_namespaces = {
        "http://purl.org/dc/terms/",
        "http://purl.org/dc/elements/1.1/",
    }
    for element in annotation.iter():
        if element.tag.startswith("{"):
            namespace, local_name = element.tag[1:].split("}", 1)
        else:
            namespace, local_name = "", element.tag
        if namespace not in date_namespaces or local_name != "created":
            continue
        for child in element.iter():
            if child is element:
                continue
            if child.tag.rsplit("}", 1)[-1] == "W3CDTF" and child.text:
                return child.text.strip()
        if element.text and element.text.strip():
            return element.text.strip()
    return ""


def read_models():
    with METADATA.open(newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    models = {}
    for row in rows:
        model_id = row.get("model_id", "").strip().upper()
        if model_id:
            models[model_id] = row.get("model_name", "").strip()
    if not models:
        raise ValueError(f"No curated model IDs found in {METADATA}")

    submission_dates = {}
    if SITE_INVENTORY.exists():
        with SITE_INVENTORY.open(newline="", encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                model_id = row.get("model_id", "").strip().upper()
                if row.get("model_origin") == "curated" and model_id in models:
                    submission_dates[model_id] = row.get("site_submission_date", "").strip()
    return models, submission_dates


def extract_dates(session, models):
    archive_url, archive_name = current_archive_url(session)
    results = {
        model_id: {
            "model_id": model_id,
            "model_name": models[model_id],
            "site_submission_date": "",
            "dcterms_created": "",
            "date_source": "",
            "xml_file": "",
            "archive_file": archive_name,
            "model_archive_url": "",
            "status": "not_found_in_current_release",
        }
        for model_id in models
    }
    found_xml = set()
    parsed_xml = set()
    invalid_xml = set()

    with session.get(archive_url, stream=True, timeout=(30, 600)) as response:
        response.raise_for_status()
        response.raw.decode_content = True
        with tarfile.open(fileobj=response.raw, mode="r|bz2") as archive:
            for member in archive:
                if not member.isfile() or not member.name.lower().endswith((".xml", ".sbml")):
                    continue
                match = MODEL_ID_RE.search(member.name)
                if not match:
                    continue
                model_id = match.group(1).upper()
                result = results.get(model_id)
                if result is None:
                    continue
                is_new_model = model_id not in found_xml
                found_xml.add(model_id)
                if not result["xml_file"]:
                    result["xml_file"] = member.name
                source = archive.extractfile(member)
                if source is None:
                    continue
                try:
                    date = created_from_xml(source.read())
                except ET.ParseError:
                    invalid_xml.add(model_id)
                    continue
                parsed_xml.add(model_id)
                if date and not result["dcterms_created"]:
                    result["dcterms_created"] = date
                    result["date_source"] = "current_release_archive"
                    result["xml_file"] = member.name
                    result["status"] = "found_in_current_release"
                if is_new_model and len(found_xml) % 100 == 0:
                    print(f"Matched archive XML for {len(found_xml)}/{len(models)} curated models",
                          flush=True)

    for model_id, result in results.items():
        if model_id in found_xml and not result["dcterms_created"]:
            if model_id not in parsed_xml and model_id in invalid_xml:
                result["status"] = "xml_parse_error_in_current_release"
            else:
                result["status"] = "no_dcterms_created_in_current_release"
    return archive_name, results


def extract_current_model_date(session, model_id):
    response = session.get(
        f"https://www.biomodels.org/model/download/{model_id}",
        timeout=(30, 120),
    )
    response.raise_for_status()
    archive_url = response.url
    with zipfile.ZipFile(BytesIO(response.content)) as model_archive:
        parsed_xml = False
        invalid_xml = False
        dates = []
        for member in model_archive.infolist():
            filename = member.filename.lower()
            if member.is_dir() or not filename.endswith((".xml", ".sbml")):
                continue
            if "manifest" in filename:
                continue
            try:
                date = created_from_xml(model_archive.read(member))
            except ET.ParseError:
                invalid_xml = True
                continue
            parsed_xml = True
            if date:
                dates.append((date, member.filename))

    unique_dates = {date for date, _ in dates}
    if len(unique_dates) > 1:
        return "", "", archive_url, "conflicting_dcterms_created_in_model_archive"
    if dates:
        date, filename = dates[0]
        return date, filename, archive_url, "found_in_current_model_archive"
    if not parsed_xml and invalid_xml:
        return "", "", archive_url, "xml_parse_error_in_model_archive"
    if not parsed_xml:
        return "", "", archive_url, "no_xml_in_model_archive"
    return "", "", archive_url, "no_dcterms_created_in_model_archive"


def write_results(results):
    temporary_path = None
    try:
        with NamedTemporaryFile(
            "w", newline="", encoding="utf-8", dir=OUT.parent,
            prefix=f".{OUT.name}.", suffix=".tmp", delete=False,
        ) as file:
            temporary_path = Path(file.name)
            writer = csv.DictWriter(file, fieldnames=OUTPUT_FIELDS)
            writer.writeheader()
            writer.writerows(results[model_id] for model_id in sorted(results))
        temporary_path.replace(OUT)
    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def main():
    models, submission_dates = read_models()
    session = requests.Session()
    session.headers.update(HEADERS)
    retry = Retry(
        total=3,
        connect=3,
        read=2,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    archive_name, results = extract_dates(session, models)
    for model_id, result in results.items():
        result["site_submission_date"] = submission_dates.get(model_id, "")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    write_results(results)

    missing_ids = [model_id for model_id in sorted(results)
                   if not results[model_id]["dcterms_created"]]
    for index, model_id in enumerate(missing_ids, start=1):
        result = results[model_id]
        try:
            date, xml_file, archive_url, status = extract_current_model_date(session, model_id)
        except (requests.RequestException, zipfile.BadZipFile) as error:
            result["status"] = f"model_archive_error:{type(error).__name__}"
            print(f"Could not read current archive for {model_id}: {type(error).__name__}",
                  flush=True)
        else:
            result["dcterms_created"] = date
            result["xml_file"] = xml_file or result["xml_file"]
            result["model_archive_url"] = archive_url
            result["status"] = status
            if date:
                result["date_source"] = "current_model_archive"
        if index % 25 == 0 or index == len(missing_ids):
            write_results(results)
            dated = sum(bool(row["dcterms_created"]) for row in results.values())
            print(f"Checked {index}/{len(missing_ids)} missing models; "
                  f"{dated}/{len(results)} now have dcterms:created", flush=True)
        if index < len(missing_ids):
            time.sleep(REQUEST_PAUSE_SECONDS)

    dated = sum(bool(row["dcterms_created"]) for row in results.values())
    print(f"Read {archive_name}; wrote {dated}/{len(results)} dcterms:created dates to {OUT}")


if __name__ == "__main__":
    main()
