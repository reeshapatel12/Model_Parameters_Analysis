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
IDENTITY_DECISIONS_FILE = "model_identity_decisions.csv"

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
    "model_structure_evidence_a",
    "sbml_sha256_a",
    "database_b",
    "model_id_b",
    "model_name_b",
    "publication_title_b",
    "publication_year_b",
    "publication_ids_b",
    "reference_evidence_b",
    "model_context_b",
    "model_structure_evidence_b",
    "sbml_sha256_b",
    "sbml_sha256_comparison",
    "reaction_structure_similarity_pct",
    "kinetic_formula_similarity_pct",
    "reaction_parameter_similarity_pct",
    "automatic_identity_assessment",
    "automatic_identity_rationale",
    "match_methods",
    "shared_identifiers",
    "publication_title_similarity_pct",
    "model_name_similarity_pct",
    "publication_evidence_strength",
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

IDENTITY_DECISION_FIELDS = [
    "database_a",
    "model_id_a",
    "database_b",
    "model_id_b",
    "identity_decision",
    "canonical_model_key",
    "reviewer",
    "review_notes",
]
IDENTITY_DECISIONS = {
    "unreviewed",
    "probable_same_model",
    "same_model",
    "different_models_same_publication",
    "different_publications",
    "uncertain",
}

IDENTITY_REVIEW_FIELDS = PAIR_FIELDS + IDENTITY_DECISION_FIELDS[4:]

IDENTITY_GROUP_FIELDS = [
    "identity_group_id",
    "identity_status",
    "member_count",
    "member_model_keys",
    "member_models",
    "confirmed_same_model_pairs",
    "probable_same_model_pairs",
    "open_candidate_pairs",
    "uncertain_candidate_pairs",
    "reviewed_distinct_candidate_pairs",
    "not_same_publication_candidate_pairs",
    "canonical_selection_status",
    "canonical_model_key",
    "canonical_model_name",
    "canonical_model_context",
    "canonical_model_structure_evidence",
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
    vcell_inventory = {
        clean(row.get("Model", "")): row
        for row in read_csv(DATA / "detailed_vcell" / "model_inventory.csv")
        if clean(row.get("Model", ""))
    }
    vcell_metadata = source_rows["VCDB (VCell)"]
    source_rows["VCDB (VCell)"] = {
        model_id: {
            **vcell_inventory.get(model_id, {}),
            **vcell_metadata.get(model_id, {}),
        }
        for model_id in vcell_metadata.keys() | vcell_inventory.keys()
    }
    return source_rows


def load_model_structure_evidence():
    sources = (
        (
            "BMDB curated",
            DATA / "detailed_curated" / "model_structure_counts.csv",
            "Model",
            ("Download status", "Compartment status"),
            ("Total species", "Total reactions", "Total compartments", "Total parameters"),
        ),
        (
            "BMDB curated",
            DATA / "detailed_curated" / "model_inventory.csv",
            "Model",
            (),
            ("Total parameters",),
        ),
        (
            "CellML (Physiome)",
            DATA / "detailed_cellml" / "cellml_model_audit.csv",
            "Model ID",
            ("Status",),
            ("Total components", "Total variables"),
        ),
        (
            "JWS",
            DATA / "jws" / "model_inventory.csv",
            "Model",
            ("Download status",),
            ("Total species", "Total reactions", "Total compartments", "Total parameters"),
        ),
        (
            "VCDB (VCell)",
            DATA / "detailed_vcell" / "model_inventory.csv",
            "Model",
            ("Download status",),
            ("Total species", "Total reactions", "Total compartments", "Total parameters"),
        ),
    )
    evidence = {}
    for database, path, model_field, status_fields, count_fields in sources:
        for row in read_csv(path):
            model_id = clean(row.get(model_field, ""))
            if not model_id:
                continue
            values = [
                f"{field}={clean(row[field])}"
                for field in status_fields
                if clean(row.get(field, ""))
            ]
            values.extend(
                f"{field}={clean(row[field])}"
                for field in count_fields
                if clean(row.get(field, ""))
            )
            key = (database, model_id)
            existing_values = evidence.get(key, "").split("; ")
            evidence[key] = "; ".join(
                value for value in dict.fromkeys(existing_values + values) if value
            )
    return evidence


def load_model_sbml_hashes():
    sources = (
        ("JWS", DATA / "jws" / "model_inventory.csv"),
        ("VCDB (VCell)", DATA / "detailed_vcell" / "model_inventory.csv"),
    )
    hashes = {}
    for database, path in sources:
        for row in read_csv(path):
            model_id = clean(row.get("Model", ""))
            digest = clean(row.get("SBML SHA256", "")).casefold()
            if model_id and digest:
                hashes[(database, model_id)] = digest
    return hashes


def normalize_signature_text(value):
    return " ".join(clean(value).casefold().split())


def load_model_reaction_signatures():
    sources = (
        ("BMDB curated", DATA / "detailed_curated" / "reaction_kinetics.csv"),
        ("JWS", DATA / "jws" / "reaction_kinetics.csv"),
        ("VCDB (VCell)", DATA / "detailed_vcell" / "reaction_kinetics.csv"),
    )
    signatures = defaultdict(
        lambda: {
            "structure": Counter(),
            "kinetic_formula": Counter(),
            "parameters": Counter(),
        }
    )
    for database, path in sources:
        with path.open(newline="", encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                model_id = clean(row.get("Model", ""))
                if not model_id:
                    continue
                model_signatures = signatures[(database, model_id)]
                participants = tuple(
                    tuple(sorted(
                        normalize_signature_text(item)
                        for item in clean(row.get(field, "")).split(";")
                        if normalize_signature_text(item)
                    ))
                    for field in ("Reactants", "Products", "Modifiers")
                )
                if any(participants):
                    model_signatures["structure"][participants] += 1

                formula = normalize_signature_text(row.get("Kinetic formula", ""))
                if formula:
                    model_signatures["kinetic_formula"][formula] += 1

                parameters = tuple(sorted(
                    normalize_signature_text(item)
                    for item in clean(row.get("Rate-law parameters", "")).split(";")
                    if normalize_signature_text(item)
                ))
                if parameters:
                    model_signatures["parameters"][parameters] += 1
    return signatures


def multiset_jaccard_pct(first, second):
    union_count = sum((first | second).values())
    if not union_count:
        return ""
    intersection_count = sum((first & second).values())
    return round(100 * intersection_count / union_count, 1)


def build_model_records():
    source_metadata = load_source_metadata()
    structure_evidence = load_model_structure_evidence()
    sbml_hashes = load_model_sbml_hashes()
    reaction_signatures = load_model_reaction_signatures()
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
            "model_structure_evidence": structure_evidence.get(model_key, ""),
            "sbml_sha256": sbml_hashes.get(model_key, ""),
            "level2_metadata": level2_row,
            "reaction_signatures": reaction_signatures.get(
                model_key,
                {
                    "structure": Counter(),
                    "kinetic_formula": Counter(),
                    "parameters": Counter(),
                },
            ),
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


def matching_structure_counts(first_evidence, second_evidence):
    required_counts = {
        "Total species",
        "Total reactions",
        "Total compartments",
        "Total parameters",
    }

    def parse_counts(evidence):
        counts = {}
        for item in evidence.split("; "):
            field, separator, value = item.partition("=")
            if separator and field in required_counts and value.isdigit():
                counts[field] = int(value)
        return counts

    first_counts = parse_counts(first_evidence)
    second_counts = parse_counts(second_evidence)
    return (
        required_counts <= first_counts.keys()
        and required_counts <= second_counts.keys()
        and all(first_counts[field] == second_counts[field] for field in required_counts)
    )


def automatic_model_identity_assessment(record_a, record_b, evidence):
    methods = evidence["methods"]
    if record_a["sbml_sha256"] and record_a["sbml_sha256"] == record_b["sbml_sha256"]:
        return (
            "probable_same_model",
            "Exact raw SBML SHA256 match; publication overlap candidate.",
        )

    if not methods.intersection({"shared_identifier", "exact_title_and_year"}):
        return "", ""
    signature_groups = (
        "structure",
        "kinetic_formula",
        "parameters",
    )
    if any(
        multiset_jaccard_pct(
            record_a["reaction_signatures"][field],
            record_b["reaction_signatures"][field],
        ) != 100.0
        for field in signature_groups
    ):
        return "", ""
    if not matching_structure_counts(
        record_a["model_structure_evidence"],
        record_b["model_structure_evidence"],
    ):
        return "", ""
    return (
        "probable_same_model",
        "Exact publication identifier/title-year evidence, equal structure counts, "
        "and 100% reaction participant, kinetic formula, and parameter overlap.",
    )


def make_pair_rows(records, pair_evidence):
    rows = []
    for (first, second), evidence in sorted(pair_evidence.items()):
        record_a, record_b = records[first], records[second]
        if record_a["database"] > record_b["database"]:
            record_a, record_b = record_b, record_a
        hash_a = record_a["sbml_sha256"]
        hash_b = record_b["sbml_sha256"]
        if hash_a and hash_b:
            hash_comparison = "identical" if hash_a == hash_b else "different"
        else:
            hash_comparison = "not_comparable"
        signatures_a = record_a["reaction_signatures"]
        signatures_b = record_b["reaction_signatures"]
        automatic_assessment, automatic_rationale = automatic_model_identity_assessment(
            record_a, record_b, evidence
        )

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
            "model_structure_evidence_a": record_a["model_structure_evidence"],
            "sbml_sha256_a": hash_a,
            "database_b": record_b["database"],
            "model_id_b": record_b["model_id"],
            "model_name_b": record_b["model_name"],
            "publication_title_b": record_b["publication_title"],
            "publication_year_b": record_b["publication_year"],
            "publication_ids_b": record_b["publication_ids"],
            "reference_evidence_b": record_b["reference_evidence"],
            "model_context_b": record_b["model_context"],
            "model_structure_evidence_b": record_b["model_structure_evidence"],
            "sbml_sha256_b": hash_b,
            "sbml_sha256_comparison": hash_comparison,
            "reaction_structure_similarity_pct": multiset_jaccard_pct(
                signatures_a["structure"], signatures_b["structure"]
            ),
            "kinetic_formula_similarity_pct": multiset_jaccard_pct(
                signatures_a["kinetic_formula"], signatures_b["kinetic_formula"]
            ),
            "reaction_parameter_similarity_pct": multiset_jaccard_pct(
                signatures_a["parameters"], signatures_b["parameters"]
            ),
            "automatic_identity_assessment": automatic_assessment,
            "automatic_identity_rationale": automatic_rationale,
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
            "publication_evidence_strength": (
                "shared_identifier" if strong_identifier_match else "title_candidate"
            ),
            "review_note": (
                "A DOI, PMID, or PMCID is shared; this supports publication identity, not model identity."
                if strong_identifier_match
                else "Title/year similarity is candidate evidence only; verify publication and model identity."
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


def identity_pair_key(row):
    first = (
        clean(row.get("database_a", "")),
        clean(row.get("model_id_a", "")),
    )
    second = (
        clean(row.get("database_b", "")),
        clean(row.get("model_id_b", "")),
    )
    if not all(first) or not all(second):
        raise ValueError("Identity decisions require both database and model IDs")
    if first[0] == second[0]:
        raise ValueError("Identity decisions must compare records from different databases")
    return tuple(sorted((first, second)))


def model_key_text(key):
    return f"{key[0]}::{key[1]}"


def parse_model_key(value):
    database, separator, model_id = clean(value).partition("::")
    if not separator or not database or not model_id:
        raise ValueError(
            "canonical_model_key must use the form '<database>::<model_id>'"
        )
    return database, model_id


def ensure_identity_decisions(candidate_rows, path):
    decisions_by_pair = {}
    if path.exists():
        existing_rows = read_csv(path)
    else:
        existing_rows = []

    for row in existing_rows:
        pair = identity_pair_key(row)
        decision = clean(row.get("identity_decision", "")).casefold() or "unreviewed"
        if decision not in IDENTITY_DECISIONS:
            raise ValueError(
                f"Invalid identity decision {decision!r} for "
                f"{model_key_text(pair[0])} and {model_key_text(pair[1])}"
            )
        canonical_model_key = clean(row.get("canonical_model_key", ""))
        if canonical_model_key and decision != "same_model":
            raise ValueError(
                "canonical_model_key is only valid for a confirmed same_model decision"
            )
        if pair in decisions_by_pair:
            raise ValueError(
                f"Duplicate identity decision for {model_key_text(pair[0])} "
                f"and {model_key_text(pair[1])}"
            )
        decisions_by_pair[pair] = {
            "database_a": pair[0][0],
            "model_id_a": pair[0][1],
            "database_b": pair[1][0],
            "model_id_b": pair[1][1],
            "identity_decision": decision,
            "canonical_model_key": canonical_model_key,
            "reviewer": clean(row.get("reviewer", "")),
            "review_notes": clean(row.get("review_notes", "")),
        }

    for candidate in candidate_rows:
        pair = identity_pair_key(candidate)
        candidate_decision = (
            candidate.get("automatic_identity_assessment") or "unreviewed"
        )
        candidate_row = {
            "database_a": pair[0][0],
            "model_id_a": pair[0][1],
            "database_b": pair[1][0],
            "model_id_b": pair[1][1],
            "identity_decision": candidate_decision,
            "canonical_model_key": "",
            "reviewer": "automatic" if candidate_decision == "probable_same_model" else "",
            "review_notes": (
                candidate.get("automatic_identity_rationale", "")
                if candidate_decision == "probable_same_model"
                else ""
            ),
        }
        existing = decisions_by_pair.get(pair)
        if existing is None:
            decisions_by_pair[pair] = candidate_row
        elif (
            existing["identity_decision"] == "unreviewed"
            and candidate_decision == "probable_same_model"
        ):
            decisions_by_pair[pair] = {
                **existing,
                "identity_decision": "probable_same_model",
                "reviewer": "automatic",
                "review_notes": candidate_row["review_notes"],
            }
        elif existing["identity_decision"] == "probable_same_model" and existing["reviewer"] == "automatic":
            if candidate_decision == "probable_same_model":
                existing["review_notes"] = candidate_row["review_notes"]
            else:
                decisions_by_pair[pair] = {
                    **existing,
                    "identity_decision": "unreviewed",
                    "canonical_model_key": "",
                    "reviewer": "",
                    "review_notes": "",
                }

    rows = [
        decisions_by_pair[pair]
        for pair in sorted(decisions_by_pair)
    ]
    write_csv(path, IDENTITY_DECISION_FIELDS, rows)
    return rows


def make_identity_review_rows(candidate_rows, decision_rows):
    decisions_by_pair = {
        identity_pair_key(row): row
        for row in decision_rows
    }
    return [
        {
            **candidate,
            **{
                field: decisions_by_pair[identity_pair_key(candidate)][field]
                for field in IDENTITY_DECISION_FIELDS[4:]
            },
        }
        for candidate in candidate_rows
    ]


def build_identity_groups(records, candidate_rows, decision_rows):
    records_by_key = {
        (record["database"], record["model_id"]): record
        for record in records
    }
    if len(records_by_key) != len(records):
        raise ValueError("Model records must be unique by database and model ID")
    parent = {key: key for key in records_by_key}

    def find(key):
        while parent[key] != key:
            parent[key] = parent[parent[key]]
            key = parent[key]
        return key

    def union(first, second):
        first_root = find(first)
        second_root = find(second)
        if first_root != second_root:
            parent[max(first_root, second_root)] = min(first_root, second_root)

    decisions_by_pair = {}
    for row in decision_rows:
        pair = identity_pair_key(row)
        if pair in decisions_by_pair:
            raise ValueError(
                f"Duplicate identity decision for {model_key_text(pair[0])} "
                f"and {model_key_text(pair[1])}"
            )
        if any(key not in records_by_key for key in pair):
            raise ValueError(
                f"Identity decision refers to an unknown model: "
                f"{model_key_text(pair[0])}, {model_key_text(pair[1])}"
            )
        decision = clean(row.get("identity_decision", "")).casefold() or "unreviewed"
        if decision not in IDENTITY_DECISIONS:
            raise ValueError(f"Invalid identity decision: {decision!r}")
        canonical_model_key = clean(row.get("canonical_model_key", ""))
        if canonical_model_key and decision != "same_model":
            raise ValueError(
                "canonical_model_key is only valid for a confirmed same_model decision"
            )
        decisions_by_pair[pair] = {
            **row,
            "identity_decision": decision,
            "canonical_model_key": canonical_model_key,
        }
        if decision in {"same_model", "probable_same_model"}:
            union(*pair)

    candidate_pairs = {identity_pair_key(row) for row in candidate_rows}
    for pair in candidate_pairs:
        if pair not in decisions_by_pair:
            raise ValueError(
                f"Missing review decision for candidate pair "
                f"{model_key_text(pair[0])}, {model_key_text(pair[1])}"
            )

    for pair, decision_row in decisions_by_pair.items():
        if (
            decision_row["identity_decision"] == "different_models_same_publication"
            and find(pair[0]) == find(pair[1])
        ):
            raise ValueError(
                "Conflicting decisions: same-model links connect "
                f"{model_key_text(pair[0])} and {model_key_text(pair[1])}, "
                "but the pair is marked different_models_same_publication"
            )

    members_by_root = defaultdict(list)
    for key, record in records_by_key.items():
        members_by_root[find(key)].append(record)

    confirmed_pair_counts = Counter()
    probable_pair_counts = Counter()
    canonical_selections = defaultdict(set)
    for pair, decision_row in decisions_by_pair.items():
        decision = decision_row["identity_decision"]
        if decision == "same_model":
            confirmed_pair_counts[find(pair[0])] += 1
        elif decision == "probable_same_model":
            probable_pair_counts[find(pair[0])] += 1
        else:
            continue
        root = find(pair[0])
        canonical_value = decision_row["canonical_model_key"]
        if canonical_value:
            canonical_key = parse_model_key(canonical_value)
            if canonical_key not in records_by_key:
                raise ValueError(f"Unknown canonical model: {canonical_value}")
            if find(canonical_key) != root:
                raise ValueError(
                    f"Canonical model {canonical_value} is not in its identity group"
                )
            canonical_selections[root].add(canonical_key)

    candidate_counts = defaultdict(Counter)
    for candidate in candidate_rows:
        pair = identity_pair_key(candidate)
        decision = decisions_by_pair[pair]["identity_decision"]
        for root in {find(key) for key in pair}:
            candidate_counts[root][decision] += 1

    groups = []
    sorted_groups = sorted(
        (sorted(members, key=lambda row: (row["database"], row["model_id"]))
         for members in members_by_root.values()),
        key=lambda members: (members[0]["database"], members[0]["model_id"]),
    )
    for number, members in enumerate(sorted_groups, start=1):
        member_keys = [
            (member["database"], member["model_id"])
            for member in members
        ]
        root = find(member_keys[0])
        selections = canonical_selections[root]
        if len(selections) > 1:
            raise ValueError(
                "A confirmed identity group has conflicting canonical selections: "
                + ", ".join(sorted(model_key_text(key) for key in selections))
            )
        if len(member_keys) == 1:
            canonical_key = member_keys[0]
            canonical_selection_status = "single_record"
        elif selections:
            canonical_key = next(iter(selections))
            canonical_selection_status = "selected"
        else:
            canonical_key = None
            canonical_selection_status = "pending"

        counts = candidate_counts[root]
        if len(member_keys) > 1 and probable_pair_counts[root]:
            identity_status = "probable_same_model"
        elif len(member_keys) > 1:
            identity_status = "confirmed_same_model"
        elif counts["probable_same_model"] or counts["unreviewed"] or counts["uncertain"]:
            identity_status = "review_pending"
        elif counts["different_models_same_publication"] or counts["different_publications"]:
            identity_status = "reviewed_nonduplicate"
        else:
            identity_status = "no_known_candidate"
        canonical_record = records_by_key.get(canonical_key, {})
        member_descriptions = [
            f"{model_key_text(key)} [{records_by_key[key]['model_name']}]"
            for key in member_keys
        ]
        group = {
            "identity_group_id": f"MODEL-{number:05d}",
            "identity_status": identity_status,
            "member_count": len(member_keys),
            "member_model_keys": "; ".join(model_key_text(key) for key in member_keys),
            "member_models": "; ".join(member_descriptions),
            "confirmed_same_model_pairs": confirmed_pair_counts[root],
            "probable_same_model_pairs": probable_pair_counts[root],
            "open_candidate_pairs": counts["unreviewed"],
            "uncertain_candidate_pairs": counts["uncertain"],
            "reviewed_distinct_candidate_pairs": counts["different_models_same_publication"],
            "not_same_publication_candidate_pairs": counts["different_publications"],
            "canonical_selection_status": canonical_selection_status,
            "canonical_model_key": (
                model_key_text(canonical_key) if canonical_key else ""
            ),
            "canonical_model_name": canonical_record.get("model_name", ""),
            "canonical_model_context": canonical_record.get("model_context", ""),
            "canonical_model_structure_evidence": canonical_record.get(
                "model_structure_evidence", ""
            ),
        }
        group.update({
            f"canonical_{field}": value
            for field, value in canonical_record.get("level2_metadata", {}).items()
        })
        groups.append(group)
    return groups


def make_identity_summary(records, candidate_rows, decision_rows, groups):
    summary = []

    def add(metric, value, definition):
        summary.append({"metric": metric, "value": value, "definition": definition})

    decisions = Counter(row["identity_decision"] for row in decision_rows)
    candidate_decisions = Counter(
        next(
            row["identity_decision"]
            for row in decision_rows
            if identity_pair_key(row) == identity_pair_key(candidate)
        )
        for candidate in candidate_rows
    )
    confirmed_groups = [
        group for group in groups if group["identity_status"] == "confirmed_same_model"
    ]
    probable_groups = [
        group for group in groups if group["identity_status"] == "probable_same_model"
    ]
    add("source_model_records", len(records), "All model records included in the comparison.")
    add("publication_candidate_pairs", len(candidate_rows), "Cross-database pairs requiring identity review.")
    for decision in sorted(IDENTITY_DECISIONS):
        add(
            f"review_decisions::{decision}",
            decisions[decision],
            f"Rows in the persistent reviewer decision file marked {decision}.",
        )
        add(
            f"candidate_decisions::{decision}",
            candidate_decisions[decision],
            f"Current publication candidate pairs marked {decision}.",
        )
    add(
        "confirmed_same_model_groups",
        len(confirmed_groups),
        "Connected groups formed only from reviewer-confirmed same_model decisions.",
    )
    add(
        "confirmed_duplicate_records",
        sum(group["member_count"] for group in confirmed_groups),
        "Source records in confirmed groups with more than one database/model record.",
    )
    add(
        "confirmed_duplicate_reductions",
        sum(group["member_count"] - 1 for group in confirmed_groups),
        "Records removed from unique-model counts if each confirmed group is counted once.",
    )
    add(
        "probable_same_model_groups",
        len(probable_groups),
        "Groups provisionally merged by the automatic evidence rule; manual review is still required.",
    )
    add(
        "probable_duplicate_reductions",
        sum(group["member_count"] - 1 for group in probable_groups),
        "Provisional record reduction if each probable group is treated as one model.",
    )
    add(
        "probable_duplicate_records",
        sum(group["member_count"] for group in probable_groups),
        "Source records in provisionally merged groups requiring manual review.",
    )
    add(
        "model_identity_groups",
        len(groups),
        "Source records grouped by confirmed and probable identity; other unresolved candidates remain separate.",
    )
    add(
        "groups_with_unresolved_candidates",
        sum(
            bool(
                group["probable_same_model_pairs"]
                or group["open_candidate_pairs"]
                or group["uncertain_candidate_pairs"]
            )
            for group in groups
        ),
        "Groups containing at least one probable, unreviewed, or uncertain candidate requiring review.",
    )
    add(
        "confirmed_groups_without_canonical_selection",
        sum(group["canonical_selection_status"] == "pending" for group in confirmed_groups),
        "Confirmed same-model groups awaiting an explicit canonical source record.",
    )
    add(
        "probable_groups_without_canonical_selection",
        sum(group["canonical_selection_status"] == "pending" for group in probable_groups),
        "Probable groups remain unselected until manually confirmed as same_model.",
    )
    return summary


def write_identity_reports(output_dir, records, candidate_rows):
    decisions_path = output_dir / IDENTITY_DECISIONS_FILE
    decision_rows = ensure_identity_decisions(candidate_rows, decisions_path)
    review_rows = make_identity_review_rows(candidate_rows, decision_rows)
    groups = build_identity_groups(records, candidate_rows, decision_rows)
    summary = make_identity_summary(records, candidate_rows, decision_rows, groups)
    level2_fields = list(records[0].get("level2_metadata", {})) if records else []
    write_csv(output_dir / "model_identity_review.csv", IDENTITY_REVIEW_FIELDS, review_rows)
    write_csv(
        output_dir / "model_identity_groups.csv",
        IDENTITY_GROUP_FIELDS + [f"canonical_{field}" for field in level2_fields],
        groups,
    )
    write_csv(output_dir / "model_identity_resolution_summary.csv", SUMMARY_FIELDS, summary)
    return decision_rows, groups, summary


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
    decision_rows, identity_groups, _ = write_identity_reports(
        output_dir, records, pair_rows
    )

    print(f"Analyzed {len(records):,} model records.")
    print(f"Found {len(pair_rows):,} cross-database model-pair matches/candidates.")
    print(
        f"Shared identifier groups: {len(identifier_groups):,}; "
        f"exact title/year groups: {len(title_year_groups):,}."
    )
    print(
        f"Identity decisions: "
        f"{sum(row['identity_decision'] == 'same_model' for row in decision_rows):,} "
        f"confirmed same-model; "
        f"{sum(row['identity_decision'] == 'probable_same_model' for row in decision_rows):,} "
        f"probable same-model; "
        f"{sum(row['identity_decision'] == 'unreviewed' for row in decision_rows):,} "
        "unreviewed."
    )
    print(
        f"Identity groups: {len(identity_groups):,}; "
        f"{sum(row['identity_status'] == 'probable_same_model' for row in identity_groups):,} "
        "probable; "
        f"{sum(row['identity_status'] == 'confirmed_same_model' for row in identity_groups):,} "
        "confirmed; "
        f"pending canonical selections: "
        f"{sum(row['canonical_selection_status'] == 'pending' for row in identity_groups):,}."
    )
    print(f"Reports written to {output_dir}")


if __name__ == "__main__":
    main()
