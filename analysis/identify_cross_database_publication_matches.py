"""Find cross-database models linked to the same publication.

Shared DOI/PMID/PMCID identifiers are the strongest match evidence. Exact or
near publication-title matches are candidates for manual review, not confirmed
duplicates. Model names and metadata are included to help review those matches.
"""

import argparse
import csv
import re
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DEFAULT_OUTPUT = DATA / "analysis" / "publication_overlap"

DATABASE_INPUTS = {
    "BMDB curated": ("curated/raw/models_metadata.csv", "model_id"),
    "CellML (Physiome)": ("physiome/raw/models_metadata.csv", "model_id"),
    "JWS": ("jws/online_model_metadata.csv", "model_id"),
    "VCDB (VCell)": ("vcell/raw/models_metadata.csv", "model_id"),
}
JWS_INVENTORY = DATA / "jws" / "model_inventory.csv"
LEVEL2_METADATA = DATA / "level2" / "model_metadata_by_model.csv"

PAIR_FIELDS = [
    "database_a",
    "model_id_a",
    "model_name_a",
    "publication_title_a",
    "publication_year_a",
    "publication_ids_a",
    "reference_evidence_a",
    "model_context_a",
    "database_b",
    "model_id_b",
    "model_name_b",
    "publication_title_b",
    "publication_year_b",
    "publication_ids_b",
    "reference_evidence_b",
    "model_context_b",
    "match_methods",
    "shared_identifiers",
    "publication_title_similarity_pct",
    "model_name_similarity_pct",
    "confidence",
    "review_note",
]

GROUP_FIELDS = [
    "group_id",
    "evidence_type",
    "reference_key",
    "publication_title",
    "publication_year",
    "publication_identifiers",
    "database_count",
    "model_count",
    "databases",
    "models",
    "interpretation",
]

SUMMARY_FIELDS = ["metric", "value", "definition"]

PAIR_SUMMARY_FIELDS = [
    "database_a",
    "database_b",
    "shared_identifier_pairs",
    "exact_title_and_year_pairs",
    "title_review_pairs",
    "near_title_review_pairs",
    "models_in_any_pair",
]

DOI_PATTERN = re.compile(r"10\.\d{4,9}/[^\s<>\"'{}\[\]|\\^`]+", re.IGNORECASE)
PMID_PATTERN = re.compile(
    r"\b(?:pmid|pubmed(?:\s+id)?)\s*[:=]?\s*(\d{4,10})\b",
    re.IGNORECASE,
)
PMID_URL_PATTERN = re.compile(
    r"pubmed\.ncbi\.nlm\.nih\.gov/(\d{4,10})", re.IGNORECASE
)
PMCID_PATTERN = re.compile(r"\bPMC\d{4,12}\b", re.IGNORECASE)
YEAR_PATTERN = re.compile(r"\b(?:18|19|20)\d{2}\b")


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def clean(value):
    return " ".join((value or "").split()).strip()


def normalize_title(value):
    value = unicodedata.normalize("NFKD", clean(value)).casefold()
    value = "".join(char for char in value if not unicodedata.combining(char))
    return " ".join(re.findall(r"[a-z0-9]+", value))


def normalize_year(value):
    match = YEAR_PATTERN.search(clean(value))
    return match.group(0) if match else ""


def extract_publication_identifiers(*values):
    text = unquote(" ".join(clean(value) for value in values if clean(value)))
    identifiers = set()

    for match in DOI_PATTERN.finditer(text):
        doi = match.group(0).casefold().rstrip(".,;:)]}>")
        if doi:
            identifiers.add(("DOI", doi))

    for match in PMID_PATTERN.finditer(text):
        identifiers.add(("PMID", match.group(1)))
    for match in PMID_URL_PATTERN.finditer(text):
        identifiers.add(("PMID", match.group(1)))

    for match in PMCID_PATTERN.finditer(text):
        identifiers.add(("PMCID", match.group(0).upper()))

    return identifiers


def load_source_metadata():
    source_rows = {}
    for database, (relative_path, key_field) in DATABASE_INPUTS.items():
        rows = read_csv(DATA / relative_path)
        source_rows[database] = {
            clean(row.get(key_field, "")): row
            for row in rows
            if clean(row.get(key_field, ""))
        }

    jws_rows = read_csv(JWS_INVENTORY)
    jws_inventory = {
        clean(row.get("Model", "")): row
        for row in jws_rows
        if clean(row.get("Model", ""))
    }
    jws_online = source_rows["JWS"]
    source_rows["JWS"] = {
        model_id: {
            **jws_online.get(model_id, {}),
            **jws_inventory.get(model_id, {}),
        }
        for model_id in jws_online.keys() | jws_inventory.keys()
    }
    return source_rows


def build_model_records():
    source_metadata = load_source_metadata()
    records = []
    seen_models = set()

    for level2_row in read_csv(LEVEL2_METADATA):
        database = clean(level2_row.get("database", ""))
        model_id = clean(level2_row.get("model_id", ""))
        if not database or not model_id:
            continue
        model_key = (database, model_id)
        if model_key in seen_models:
            raise ValueError(f"Duplicate model row in Level 2 metadata: {model_key}")
        seen_models.add(model_key)

        source_row = source_metadata.get(database, {}).get(model_id, {})
        publication_title = clean(
            level2_row.get("publication_title", "")
            or source_row.get("publication_title", "")
        )
        publication_year = normalize_year(
            level2_row.get("publication_year", "")
            or source_row.get("publication_year", "")
        )
        model_name = clean(source_row.get("model_name", "")) or model_id

        raw_publication_id = clean(source_row.get("publication_id", ""))
        if raw_publication_id == model_id:
            raw_publication_id = ""
        reference_values = [
            level2_row.get("publication_ids", ""),
            raw_publication_id,
            source_row.get("doi", ""),
            source_row.get("pubmed_id", ""),
            source_row.get("publication_url", ""),
            source_row.get("citation", ""),
            source_row.get("manuscript_source_url", ""),
        ]
        identifiers = extract_publication_identifiers(*reference_values)
        publication_ids = "; ".join(
            f"{kind}:{value}" for kind, value in sorted(identifiers)
        )
        reference_evidence = "; ".join(
            dict.fromkeys(clean(value) for value in reference_values if clean(value))
        )

        context_fields = {
            "organism": ("organism", "Organism"),
            "tissue": ("tissue", "Tissue"),
            "cell_type": ("cell_type",),
            "disease": ("disease",),
            "pathway": ("pathway",),
            "process": ("process", "Process"),
            "model_type": ("model_type", "Model type"),
            "modeling_approach": ("modeling_approach",),
            "journal": ("journal",),
        }
        context_values = []
        for field, keys in context_fields.items():
            value = next(
                (source_row.get(key, "") for key in keys if clean(source_row.get(key, ""))),
                "",
            )
            if clean(value):
                context_values.append(f"{field}={clean(value)}")
        model_context = "; ".join(context_values)

        records.append({
            "database": database,
            "model_id": model_id,
            "model_name": model_name,
            "publication_title": publication_title,
            "normalized_title": normalize_title(publication_title),
            "publication_year": publication_year,
            "identifiers": identifiers,
            "publication_ids": publication_ids,
            "reference_evidence": reference_evidence,
            "model_context": model_context,
        })

    return records


def pair_key(first, second):
    return (first, second) if first < second else (second, first)


def add_pair_evidence(pair_evidence, first, second, method, identifier=None):
    if first == second:
        return
    pair = pair_key(first, second)
    entry = pair_evidence.setdefault(
        pair, {"methods": set(), "identifiers": set(), "title_similarity": 0.0}
    )
    entry["methods"].add(method)
    if identifier:
        entry["identifiers"].add(identifier)


def add_identifier_matches(records, pair_evidence):
    by_identifier = defaultdict(list)
    for index, record in enumerate(records):
        for identifier in record["identifiers"]:
            by_identifier[identifier].append(index)

    shared_groups = {}
    for identifier, indices in by_identifier.items():
        if len({records[index]["database"] for index in indices}) < 2:
            continue
        shared_groups[identifier] = indices
        for first, second in combinations(indices, 2):
            if records[first]["database"] != records[second]["database"]:
                kind, value = identifier
                add_pair_evidence(
                    pair_evidence,
                    first,
                    second,
                    "shared_identifier",
                    f"{kind}:{value}",
                )
    return shared_groups


def add_title_matches(records, pair_evidence):
    by_title = defaultdict(list)
    for index, record in enumerate(records):
        if record["normalized_title"]:
            by_title[record["normalized_title"]].append(index)

    exact_title_year_groups = {}
    for title, indices in by_title.items():
        years = defaultdict(list)
        for index in indices:
            year = records[index]["publication_year"]
            if year:
                years[year].append(index)

        for year, year_indices in years.items():
            if len({records[index]["database"] for index in year_indices}) >= 2:
                exact_title_year_groups[(title, year)] = year_indices

        for first, second in combinations(indices, 2):
            first_record = records[first]
            second_record = records[second]
            if first_record["database"] == second_record["database"]:
                continue
            first_year = first_record["publication_year"]
            second_year = second_record["publication_year"]
            if first_year and second_year and first_year == second_year:
                method = "exact_title_and_year"
            elif first_year and second_year:
                method = "exact_title_year_conflict"
            else:
                method = "exact_title_year_missing"
            add_pair_evidence(pair_evidence, first, second, method)

    return exact_title_year_groups


def add_near_title_candidates(records, pair_evidence):
    by_title_prefix = defaultdict(list)
    for index, record in enumerate(records):
        tokens = record["normalized_title"].split()
        if len(tokens) >= 5 and len(record["normalized_title"]) >= 35:
            by_title_prefix[" ".join(tokens[:2])].append(index)

    near_title_pairs = set()
    for indices in by_title_prefix.values():
        for first, second in combinations(indices, 2):
            first_record = records[first]
            second_record = records[second]
            if first_record["database"] == second_record["database"]:
                continue
            if first_record["normalized_title"] == second_record["normalized_title"]:
                continue
            first_year = first_record["publication_year"]
            second_year = second_record["publication_year"]
            if first_year and second_year and first_year != second_year:
                continue
            similarity = SequenceMatcher(
                None,
                first_record["normalized_title"],
                second_record["normalized_title"],
                autojunk=False,
            ).ratio()
            if similarity < 0.94:
                continue
            pair = pair_key(first, second)
            if pair in pair_evidence and "shared_identifier" in pair_evidence[pair]["methods"]:
                continue
            add_pair_evidence(pair_evidence, first, second, "near_title_candidate")
            pair_evidence[pair]["title_similarity"] = max(
                pair_evidence[pair]["title_similarity"], similarity
            )
            near_title_pairs.add(pair)
    return near_title_pairs


def text_similarity(first, second):
    first = normalize_title(first)
    second = normalize_title(second)
    if not first or not second:
        return ""
    return round(100 * SequenceMatcher(None, first, second, autojunk=False).ratio(), 1)


def make_pair_rows(records, pair_evidence):
    rows = []
    for (first, second), evidence in sorted(pair_evidence.items()):
        record_a, record_b = records[first], records[second]
        if record_a["database"] > record_b["database"]:
            record_a, record_b = record_b, record_a

        methods = sorted(evidence["methods"])
        strong_identifier_match = "shared_identifier" in evidence["methods"]
        rows.append({
            "database_a": record_a["database"],
            "model_id_a": record_a["model_id"],
            "model_name_a": record_a["model_name"],
            "publication_title_a": record_a["publication_title"],
            "publication_year_a": record_a["publication_year"],
            "publication_ids_a": record_a["publication_ids"],
            "reference_evidence_a": record_a["reference_evidence"],
            "model_context_a": record_a["model_context"],
            "database_b": record_b["database"],
            "model_id_b": record_b["model_id"],
            "model_name_b": record_b["model_name"],
            "publication_title_b": record_b["publication_title"],
            "publication_year_b": record_b["publication_year"],
            "publication_ids_b": record_b["publication_ids"],
            "reference_evidence_b": record_b["reference_evidence"],
            "model_context_b": record_b["model_context"],
            "match_methods": "; ".join(methods),
            "shared_identifiers": "; ".join(sorted(evidence["identifiers"])),
            "publication_title_similarity_pct": (
                round(evidence["title_similarity"] * 100, 1)
                if evidence["title_similarity"]
                else text_similarity(
                    record_a["publication_title"], record_b["publication_title"]
                )
            ),
            "model_name_similarity_pct": text_similarity(
                record_a["model_name"], record_b["model_name"]
            ),
            "confidence": "high" if strong_identifier_match else "candidate",
            "review_note": (
                "A DOI, PMID, or PMCID is shared; verify the source metadata."
                if strong_identifier_match
                else "Title similarity is a candidate only; manually verify the cited work."
            ),
        })
    return rows


def make_group_rows(records, identifier_groups, title_year_groups):
    groups = []
    for (kind, value), indices in identifier_groups.items():
        groups.append({
            "evidence_type": f"shared_{kind.lower()}",
            "reference_key": f"{kind}:{value}",
            "indices": indices,
            "interpretation": "Strong reference-identifier evidence; not proof of identical model content.",
        })
    for (title, year), indices in title_year_groups.items():
        groups.append({
            "evidence_type": "exact_title_and_year",
            "reference_key": f"{title}|{year}",
            "indices": indices,
            "interpretation": "Candidate publication group; exact title and year still require reference review.",
        })

    groups.sort(key=lambda group: (group["evidence_type"], group["reference_key"]))
    rows = []
    for number, group in enumerate(groups, start=1):
        members = [records[index] for index in group["indices"]]
        databases = sorted({member["database"] for member in members})
        if len(databases) < 2:
            continue
        titles = Counter(
            member["publication_title"]
            for member in members
            if member["publication_title"]
        )
        years = sorted({
            member["publication_year"]
            for member in members
            if member["publication_year"]
        })
        identifiers = sorted({
            identifier
            for member in members
            for identifier in member["identifiers"]
        })
        rows.append({
            "group_id": f"PUB-{number:05d}",
            "evidence_type": group["evidence_type"],
            "reference_key": group["reference_key"],
            "publication_title": titles.most_common(1)[0][0] if titles else "",
            "publication_year": "; ".join(years),
            "publication_identifiers": "; ".join(
                f"{kind}:{value}" for kind, value in identifiers
            ),
            "database_count": len(databases),
            "model_count": len(members),
            "databases": "; ".join(databases),
            "models": "; ".join(
                f"{member['database']}:{member['model_id']} [{member['model_name']}]"
                for member in sorted(
                    members, key=lambda item: (item["database"], item["model_id"])
                )
            ),
            "interpretation": group["interpretation"],
        })
    return rows


def make_summary_rows(
    records,
    pair_rows,
    identifier_groups,
    title_year_groups,
    near_title_pairs,
):
    summary = []

    def add(metric, value, definition):
        summary.append({"metric": metric, "value": value, "definition": definition})

    add(
        "models_analyzed",
        len(records),
        "Model records in data/level2/model_metadata_by_model.csv; BMDB scope is curated models only.",
    )
    models_with_reference = sum(
        bool(record["publication_title"] or record["publication_year"] or record["identifiers"])
        for record in records
    )
    add(
        "models_with_publication_metadata",
        models_with_reference,
        "Models with a publication title, year, or recognized DOI/PMID/PMCID.",
    )
    for database in sorted({record["database"] for record in records}):
        source_records = [record for record in records if record["database"] == database]
        source_with_reference = sum(
            bool(record["publication_title"] or record["publication_year"] or record["identifiers"])
            for record in source_records
        )
        add(
            f"models_with_publication_metadata::{database}",
            source_with_reference,
            f"Models with title, year, or recognized identifier out of {len(source_records)} analyzed records.",
        )
        for metric, predicate, description in (
            (
                "models_with_publication_title",
                lambda record: bool(record["publication_title"]),
                "models with a publication title",
            ),
            (
                "models_with_recognized_publication_identifier",
                lambda record: bool(record["identifiers"]),
                "models with a recognized DOI, PMID, or PMCID",
            ),
            (
                "models_with_publication_year",
                lambda record: bool(record["publication_year"]),
                "models with a publication year",
            ),
        ):
            count = sum(predicate(record) for record in source_records)
            add(
                f"{metric}::{database}",
                count,
                f"{description} out of {len(source_records)} analyzed records.",
            )
        add(
            f"pct_with_any_publication_metadata::{database}",
            round(100 * source_with_reference / len(source_records), 2)
            if source_records else 0,
            "Percentage of analyzed records with a title, year, or recognized identifier.",
        )

    id_pair_rows = [
        row for row in pair_rows if "shared_identifier" in row["match_methods"].split("; ")
    ]
    exact_pair_rows = [
        row for row in pair_rows if "exact_title_and_year" in row["match_methods"].split("; ")
    ]
    title_review_pair_rows = [
        row for row in pair_rows
        if any(method in row["match_methods"].split("; ") for method in (
            "exact_title_year_missing",
            "exact_title_year_conflict",
        ))
    ]
    near_pair_rows = [
        row for row in pair_rows
        if "near_title_candidate" in row["match_methods"].split("; ")
    ]
    models_in_id_matches = {
        (row[f"database_{side}"], row[f"model_id_{side}"])
        for row in id_pair_rows
        for side in ("a", "b")
    }
    add(
        "cross_database_model_pairs_sharing_identifier",
        len(id_pair_rows),
        "Unique cross-database model pairs sharing at least one normalized DOI, PMID, or PMCID.",
    )
    add(
        "models_in_shared_identifier_pairs",
        len(models_in_id_matches),
        "Unique database/model records participating in a shared-identifier pair.",
    )
    add(
        "shared_identifier_groups",
        len(identifier_groups),
        "Distinct normalized identifier keys linked to models in at least two databases; DOI/PMID/PMCID keys are not merged without a shared identifier.",
    )
    for kind in ("DOI", "PMID", "PMCID"):
        count = sum(identifier_kind == kind for identifier_kind, _ in identifier_groups)
        add(
            f"shared_{kind.lower()}_groups",
            count,
            f"Shared {kind} identifier keys present in at least two databases.",
        )
    add(
        "exact_title_and_year_groups",
        len(title_year_groups),
        "Distinct normalized publication titles with the same reported year in at least two databases; candidate groups, not confirmed identities.",
    )
    add(
        "cross_database_model_pairs_exact_title_and_year",
        len(exact_pair_rows),
        "Unique model pairs with exact normalized publication titles and matching non-empty years.",
    )
    add(
        "exact_title_pairs_missing_or_conflicting_year",
        len(title_review_pair_rows),
        "Pairs with identical normalized titles but a missing or conflicting year; manual review recommended.",
    )
    add(
        "near_title_candidate_pairs",
        len(near_pair_rows),
        "Pairs with high title-string similarity and compatible reported years; always require manual review.",
    )
    add(
        "all_cross_database_candidate_pairs",
        len(pair_rows),
        "Unique model pairs with shared identifiers, exact title evidence, or near-title candidate evidence; not a count of unique publications.",
    )
    return summary


def make_database_pair_summary(pair_rows):
    grouped = defaultdict(list)
    for row in pair_rows:
        key = tuple(sorted((row["database_a"], row["database_b"])))
        grouped[key].append(row)

    rows = []
    for (database_a, database_b), pair_group in sorted(grouped.items()):
        direct = [
            row for row in pair_group
            if "shared_identifier" in row["match_methods"].split("; ")
        ]
        exact = [
            row for row in pair_group
            if "exact_title_and_year" in row["match_methods"].split("; ")
        ]
        title_review = [
            row for row in pair_group
            if any(method in row["match_methods"].split("; ") for method in (
                "exact_title_year_missing",
                "exact_title_year_conflict",
            ))
        ]
        near = [
            row for row in pair_group
            if "near_title_candidate" in row["match_methods"].split("; ")
        ]
        models = {
            (row[f"database_{side}"], row[f"model_id_{side}"])
            for row in pair_group
            for side in ("a", "b")
        }
        rows.append({
            "database_a": database_a,
            "database_b": database_b,
            "shared_identifier_pairs": len(direct),
            "exact_title_and_year_pairs": len(exact),
            "title_review_pairs": len(title_review),
            "near_title_review_pairs": len(near),
            "models_in_any_pair": len(models),
        })
    return rows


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


def main():
    parser = argparse.ArgumentParser(
        description="Find cross-database model records linked to the same publication."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Directory for CSV reports (default: {DEFAULT_OUTPUT.relative_to(ROOT)}).",
    )
    args = parser.parse_args()
    output_dir = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    records = build_model_records()
    pair_evidence = {}
    identifier_groups = add_identifier_matches(records, pair_evidence)
    title_year_groups = add_title_matches(records, pair_evidence)
    near_title_pairs = add_near_title_candidates(records, pair_evidence)
    pair_rows = make_pair_rows(records, pair_evidence)
    group_rows = make_group_rows(records, identifier_groups, title_year_groups)
    summary_rows = make_summary_rows(
        records,
        pair_rows,
        identifier_groups,
        title_year_groups,
        near_title_pairs,
    )
    database_pair_rows = make_database_pair_summary(pair_rows)

    write_csv(output_dir / "publication_match_pairs.csv", PAIR_FIELDS, pair_rows)
    write_csv(output_dir / "publication_match_groups.csv", GROUP_FIELDS, group_rows)
    write_csv(output_dir / "publication_overlap_summary.csv", SUMMARY_FIELDS, summary_rows)
    write_csv(
        output_dir / "publication_matches_by_database_pair.csv",
        PAIR_SUMMARY_FIELDS,
        database_pair_rows,
    )

    print(f"Analyzed {len(records):,} model records.")
    print(f"Found {len(pair_rows):,} cross-database model-pair matches/candidates.")
    print(
        f"Shared identifier groups: {len(identifier_groups):,}; "
        f"exact title/year groups: {len(title_year_groups):,}."
    )
    print(f"Reports written to {output_dir}")


if __name__ == "__main__":
    main()
