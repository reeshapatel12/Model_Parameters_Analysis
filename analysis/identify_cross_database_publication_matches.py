"""Find cross-database models with publication or model-name connections.

Publication and model-name matches are review candidates, not confirmed
duplicates. Strong identity evidence is reported separately from weak leads.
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
    "publication_title_source_a",
    "publication_year_a",
    "publication_year_source_a",
    "publication_ids_a",
    "publication_reference_text_a",
    "reference_evidence_a",
    "model_context_a",
    "model_structure_evidence_a",
    "sbml_sha256_a",
    "database_b",
    "model_id_b",
    "model_name_b",
    "publication_title_b",
    "publication_title_source_b",
    "publication_year_b",
    "publication_year_source_b",
    "publication_ids_b",
    "publication_reference_text_b",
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
    "description_title_evidence",
    "shared_model_name_tokens",
    "shared_reaction_signature_count",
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
    "potentially_similar",
    "probable_same_model",
    "same_model",
    "different_models_same_publication",
    "different_publications",
    "uncertain",
}
AUTOMATIC_IDENTITY_DECISIONS = {"potentially_similar", "probable_same_model"}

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
    "potentially_similar_candidate_pairs",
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
    "total_candidate_pairs",
    "shared_identifier_pairs",
    "exact_title_and_year_pairs",
    "title_review_pairs",
    "description_title_mention_pairs",
    "model_name_token_overlap_pairs",
    "reaction_signature_overlap_pairs",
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
DESCRIPTION_REFERENCE_PATTERN = re.compile(
    r"(?:original\s+(?:paper|publication)\s+reference\s+is\s+cited\s+below\s*:|"
    r"original\s+publication\s*:)",
    re.IGNORECASE,
)
DESCRIPTION_SECTION_PATTERN = re.compile(
    r"\b(?:kinetic\s+scheme|model\s+equations|model\s+code\s+files|"
    r"model\s+status|model\s+structure|schematic(?:\s+diagram)?|"
    r"diagram\s+depicting|image\s+depicting|references?)\b",
    re.IGNORECASE,
)
MODEL_NAME_STOPWORDS = {
    "model", "models", "human", "mouse", "rat", "cell", "cellml", "vcell",
    "jws", "biomodel", "based", "the", "of", "an", "with", "without", "in",
    "on", "for", "and", "by", "from", "to", "as", "study", "analysis",
    "mathematical", "computational", "dynamic", "dynamics", "signaling",
    "signalling", "mechanism", "mechanisms", "regulation", "regulatory",
    "modeling", "modelling", "physiological", "physiology", "cardiac",
    "activation", "system", "control", "oscillations", "single", "states",
    "application", "induced", "version", "simple", "metabolic", "diabetic",
    "effect", "effects", "response", "responses", "pathway", "pathways",
    "simulation", "simulations", "quantitative", "quantification", "kinetic",
    "kinetics", "cycle", "cycles", "cellular", "biochemical", "biological",
    "electrical", "network", "networks",
}
MODEL_NAME_TOKEN_FREQUENCY_LIMIT = 50
NEAR_TITLE_SIMILARITY_THRESHOLD = 0.8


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


def extract_description_reference(description):
    description = clean(description)
    if not description:
        return ""
    marker = DESCRIPTION_REFERENCE_PATTERN.search(description)
    if marker:
        reference = description[marker.end():]
        section = DESCRIPTION_SECTION_PATTERN.search(reference)
        if section:
            reference = reference[:section.start()]
        return clean(reference)[:1600]

    identifier_matches = [
        match
        for pattern in (DOI_PATTERN, PMID_PATTERN, PMID_URL_PATTERN, PMCID_PATTERN)
        for match in pattern.finditer(description)
    ]
    if not identifier_matches:
        return ""
    first = min(identifier_matches, key=lambda match: match.start())
    return clean(description[max(0, first.start() - 180):first.end() + 260])


def publication_title_from_description_reference(reference):
    reference = clean(reference)
    year = YEAR_PATTERN.search(reference)
    if not year:
        return ""
    before_year = reference[:year.start()].strip()
    quoted = re.search(r"""['"“](.+?)['"”]""", before_year)
    if quoted:
        title = quoted.group(1).strip(" ,.;:’'\"“”")
        return title if len(normalize_title(title)) >= 20 else ""

    def looks_like_author_name(value):
        value = clean(value).strip(" .")
        return bool(
            re.fullmatch(r"(?:[A-Z]\.\s*){1,3}[A-Z][A-Za-z’'-]+", value)
            or re.fullmatch(
                r"[A-Z][A-Za-z’'-]+\s+[A-Z]\.?(?:\s+[A-Z]\.?)?\s+"
                r"[A-Z][A-Za-z’'-]+",
                value,
            )
            or re.fullmatch(
                r"[A-Z][A-Za-z’'-]+\s+[A-Z]\.?(?:\s+[A-Z]\.?)?",
                value,
            )
            or re.fullmatch(
                r"[A-Z][A-Za-z’'-]+(?:\s+[A-Z][A-Za-z’'-]+){1,2}",
                value,
            )
            or re.fullmatch(r"[A-Z][A-Za-z’'-]+", value)
            or re.fullmatch(
                r"[A-Z][A-Za-z’'-]+(?:\s+[A-Z]\.?)?\s+et\s+al\.?",
                value,
                re.IGNORECASE,
            )
            or re.fullmatch(
                r"[A-Z][A-Za-z’'-]+(?:\s+[A-Z][A-Za-z’'-]+){0,2}\s+et\s+al\.?",
                value,
                re.IGNORECASE,
            )
        )

    for boundary in re.finditer(r"[.,;]\s+", before_year):
        title = before_year[:boundary.start()].strip(" ,.;:")
        remainder = before_year[boundary.end():]
        author_text = re.sub(r"\s+(?:and|&)\s+", ",", remainder)
        author_segments = [
            clean(segment).strip(" .")
            for segment in author_text.split(",")
            if looks_like_author_name(segment)
        ]
        has_author_initials = bool(re.search(r"\b[A-Z]\.", author_text))
        has_et_al = bool(re.search(r"\bet\s+al\.?", author_text, re.IGNORECASE))
        has_multiple_surnames = sum(
            bool(re.fullmatch(r"[A-Z][A-Za-z’'-]+", segment))
            for segment in author_segments
        ) >= 2
        if (
            author_segments
            and (has_author_initials or has_et_al or has_multiple_surnames)
            and len(normalize_title(title)) >= 20
        ):
            return title.strip(" '\"“”")
    return ""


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
        description = clean(source_row.get("description", ""))
        description_reference = extract_description_reference(description)
        description_title = publication_title_from_description_reference(
            description_reference
        )
        publication_title = clean(
            level2_row.get("publication_title", "")
            or source_row.get("publication_title", "")
            or description_title
        )
        if clean(level2_row.get("publication_title", "")):
            publication_title_source = "Level 2 metadata"
        elif clean(source_row.get("publication_title", "")):
            publication_title_source = "source metadata"
        elif description_title:
            publication_title_source = "CellML description citation"
        else:
            publication_title_source = ""
        publication_year = normalize_year(
            level2_row.get("publication_year", "")
            or source_row.get("publication_year", "")
            or description_reference
        )
        if clean(level2_row.get("publication_year", "")):
            publication_year_source = "Level 2 metadata"
        elif clean(source_row.get("publication_year", "")):
            publication_year_source = clean(
                source_row.get("publication_year_source", "")
            ) or "source metadata"
        elif normalize_year(description_reference):
            publication_year_source = "CellML description citation"
        else:
            publication_year_source = ""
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
            source_row.get("model_url", ""),
            source_row.get("source_url", ""),
            source_row.get("repository_url", ""),
        ]
        identifiers = extract_publication_identifiers(*reference_values, description)
        description_identifiers = extract_publication_identifiers(description)
        publication_ids = "; ".join(
            f"{kind}:{value}" for kind, value in sorted(identifiers)
        )
        if description_reference:
            reference_values.append(
                f"Description citation excerpt: {description_reference}"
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
            "publication_title_source": publication_title_source,
            "normalized_title": normalize_title(publication_title),
            "publication_year": publication_year,
            "publication_year_source": publication_year_source,
            "identifiers": identifiers,
            "description_identifiers": description_identifiers,
            "description_text": normalize_title(description),
            "publication_reference_text": description_reference,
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
        pair,
        {
            "methods": set(),
            "identifiers": set(),
            "description_title_evidence": set(),
            "model_name_tokens": set(),
            "reaction_signatures": set(),
            "title_similarity": 0.0,
        },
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
                if (
                    identifier in records[first]["description_identifiers"]
                    or identifier in records[second]["description_identifiers"]
                ):
                    pair_evidence[pair_key(first, second)]["methods"].add(
                        "description_reference_identifier"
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
            similarity = SequenceMatcher(
                None,
                first_record["normalized_title"],
                second_record["normalized_title"],
                autojunk=False,
            ).ratio()
            if similarity < NEAR_TITLE_SIMILARITY_THRESHOLD:
                continue
            pair = pair_key(first, second)
            if pair in pair_evidence and "shared_identifier" in pair_evidence[pair]["methods"]:
                continue
            method = (
                "near_title_year_conflict"
                if first_year and second_year and first_year != second_year
                else "near_title_candidate"
            )
            add_pair_evidence(pair_evidence, first, second, method)
            pair_evidence[pair]["title_similarity"] = max(
                pair_evidence[pair]["title_similarity"], similarity
            )
            near_title_pairs.add(pair)
    return near_title_pairs


def add_description_title_matches(records, pair_evidence):
    titled_records = [
        index for index, record in enumerate(records)
        if len(record["normalized_title"]) >= 24
        and len(record["normalized_title"].split()) >= 4
    ]
    for title_index in titled_records:
        title_record = records[title_index]
        title = title_record["normalized_title"]
        for description_index, description_record in enumerate(records):
            if title_record["database"] == description_record["database"]:
                continue
            if title not in description_record["description_text"]:
                continue
            add_pair_evidence(
                pair_evidence,
                title_index,
                description_index,
                "description_title_mention",
            )
            pair_evidence[pair_key(title_index, description_index)][
                "description_title_evidence"
            ].add(
                f"{description_record['database']}:{description_record['model_id']} "
                f"description mentions: {title_record['publication_title']}"
            )


def add_model_name_token_matches(records, pair_evidence):
    by_token = defaultdict(list)
    for index, record in enumerate(records):
        tokens = {
            token
            for raw_token in normalize_title(record["model_name"]).split()
            for token in (re.sub(r"\d+$", "", raw_token),)
            if len(token) >= 6 and token not in MODEL_NAME_STOPWORDS
        }
        for token in tokens:
            by_token[token].append(index)

    for token, indices in by_token.items():
        if len(indices) > MODEL_NAME_TOKEN_FREQUENCY_LIMIT:
            continue
        for first, second in combinations(indices, 2):
            if records[first]["database"] == records[second]["database"]:
                continue
            add_pair_evidence(
                pair_evidence, first, second, "shared_model_name_token"
            )
            pair_evidence[pair_key(first, second)]["model_name_tokens"].add(token)


def add_reaction_signature_matches(records, pair_evidence):
    by_signature = defaultdict(list)
    for index, record in enumerate(records):
        for signature, count in record["reaction_signatures"]["structure"].items():
            if count:
                by_signature[signature].append(index)

    for signature, indices in by_signature.items():
        for first, second in combinations(indices, 2):
            if records[first]["database"] == records[second]["database"]:
                continue
            add_pair_evidence(
                pair_evidence, first, second, "shared_reaction_signature"
            )
            pair_evidence[pair_key(first, second)]["reaction_signatures"].add(
                signature
            )


def add_sbml_hash_matches(records, pair_evidence):
    by_hash = defaultdict(list)
    for index, record in enumerate(records):
        if record["sbml_sha256"]:
            by_hash[record["sbml_sha256"]].append(index)
    for digest, indices in by_hash.items():
        for first, second in combinations(indices, 2):
            if records[first]["database"] != records[second]["database"]:
                add_pair_evidence(
                    pair_evidence, first, second, "shared_sbml_sha256"
                )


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
            "Exact raw SBML SHA256 match across distinct database records; "
            "strong byte-level evidence, not manual confirmation.",
        )

    if not methods:
        return "", ""

    publication_methods = {"shared_identifier", "exact_title_and_year"}
    if methods.intersection(publication_methods):
        signature_groups = ("structure", "kinetic_formula", "parameters")
        if (
            all(
                multiset_jaccard_pct(
                    record_a["reaction_signatures"][field],
                    record_b["reaction_signatures"][field],
                ) == 100.0
                for field in signature_groups
            )
            and matching_structure_counts(
                record_a["model_structure_evidence"],
                record_b["model_structure_evidence"],
            )
        ):
            return (
                "probable_same_model",
                "Exact publication identifier/title-year evidence, equal structure "
                "counts, and 100% reaction participant, kinetic formula, and "
                "parameter overlap.",
            )

    reasons = []
    if "description_reference_identifier" in methods:
        reasons.append("publication identifiers occur in a model description")
    elif "shared_identifier" in methods:
        reasons.append("a DOI, PMID, or PMCID is shared")
    if "exact_title_and_year" in methods:
        reasons.append("publication title and year match exactly")
    elif "description_title_mention" in methods:
        reasons.append("one model description mentions the other publication title")
    elif "near_title_candidate" in methods or "near_title_year_conflict" in methods:
        reasons.append("publication titles are similar but not identical")
    if "shared_reaction_signature" in methods:
        reasons.append("at least one normalized reaction-participant signature is shared")
    if "shared_model_name_token" in methods:
        reasons.append("model names share token(s): " + ", ".join(sorted(evidence["model_name_tokens"])))
    rationale = "; ".join(reasons) or "cross-database candidate evidence requires review"
    return "potentially_similar", rationale + "; this is not proof of model identity."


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
        methods_set = evidence["methods"]
        if "shared_sbml_sha256" in methods_set:
            evidence_strength = "identical_sbml_hash"
        elif strong_identifier_match:
            evidence_strength = "shared_publication_identifier"
        elif methods_set.intersection({
            "exact_title_and_year",
            "exact_title_year_missing",
            "exact_title_year_conflict",
            "description_title_mention",
        }):
            evidence_strength = "publication_title_evidence"
        elif "shared_reaction_signature" in methods_set:
            evidence_strength = "reaction_signature_overlap"
        elif methods_set.intersection({"near_title_candidate", "near_title_year_conflict"}):
            evidence_strength = "near_publication_title"
        else:
            evidence_strength = "weak_model_name_overlap"

        review_notes = []
        if strong_identifier_match:
            review_notes.append(
                "A DOI, PMID, or PMCID is shared; this supports publication identity, not model identity."
            )
        if "description_reference_identifier" in methods_set:
            review_notes.append(
                "At least one shared publication identifier was found in a model description; inspect the citation context."
            )
        if "description_title_mention" in methods_set:
            review_notes.append(
                "A publication title appears in a model description; this may indicate a shared paper, not identical models."
            )
        if methods_set.intersection({"near_title_candidate", "near_title_year_conflict"}):
            review_notes.append(
                f"Publication-title similarity is at least {NEAR_TITLE_SIMILARITY_THRESHOLD:.0%}; verify the citation and year."
            )
        if "shared_reaction_signature" in methods_set:
            review_notes.append(
                "At least one normalized reaction-participant signature is shared; this alone does not establish model identity."
            )
        if "shared_sbml_sha256" in methods_set:
            review_notes.append(
                "Raw SBML SHA256 values match exactly; this is strong byte-level evidence, not manual confirmation."
            )
        if "shared_model_name_token" in methods_set:
            review_notes.append(
                "Shared model-name tokens are weak leads; verify biological context and publication evidence."
            )
        if not review_notes:
            review_notes.append(
                "Title/year evidence is a review lead only; verify publication and model identity."
            )
        rows.append({
            "database_a": record_a["database"],
            "model_id_a": record_a["model_id"],
            "model_name_a": record_a["model_name"],
            "publication_title_a": record_a["publication_title"],
            "publication_title_source_a": record_a["publication_title_source"],
            "publication_year_a": record_a["publication_year"],
            "publication_year_source_a": record_a["publication_year_source"],
            "publication_ids_a": record_a["publication_ids"],
            "publication_reference_text_a": record_a["publication_reference_text"],
            "reference_evidence_a": record_a["reference_evidence"],
            "model_context_a": record_a["model_context"],
            "model_structure_evidence_a": record_a["model_structure_evidence"],
            "sbml_sha256_a": hash_a,
            "database_b": record_b["database"],
            "model_id_b": record_b["model_id"],
            "model_name_b": record_b["model_name"],
            "publication_title_b": record_b["publication_title"],
            "publication_title_source_b": record_b["publication_title_source"],
            "publication_year_b": record_b["publication_year"],
            "publication_year_source_b": record_b["publication_year_source"],
            "publication_ids_b": record_b["publication_ids"],
            "publication_reference_text_b": record_b["publication_reference_text"],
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
            "description_title_evidence": "; ".join(
                sorted(evidence["description_title_evidence"])
            ),
            "shared_model_name_tokens": "; ".join(
                sorted(evidence["model_name_tokens"])
            ),
            "shared_reaction_signature_count": len(evidence["reaction_signatures"]),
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
            "publication_evidence_strength": evidence_strength,
            "review_note": " ".join(review_notes),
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
            (
                "models_with_description_citation_title",
                lambda record: record["publication_title_source"]
                == "CellML description citation",
                "models with a publication title parsed from a CellML description",
            ),
            (
                "models_with_description_citation_year",
                lambda record: record["publication_year_source"]
                == "CellML description citation",
                "models with a publication year parsed from a CellML description",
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
        if set(row["match_methods"].split("; ")).intersection({
            "near_title_candidate",
            "near_title_year_conflict",
        })
    ]
    description_title_rows = [
        row for row in pair_rows
        if "description_title_mention" in row["match_methods"].split("; ")
    ]
    model_name_rows = [
        row for row in pair_rows
        if "shared_model_name_token" in row["match_methods"].split("; ")
    ]
    reaction_signature_rows = [
        row for row in pair_rows
        if "shared_reaction_signature" in row["match_methods"].split("; ")
    ]
    identical_hash_rows = [
        row for row in pair_rows
        if "shared_sbml_sha256" in row["match_methods"].split("; ")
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
    add(
        "models_with_identifiers_from_descriptions",
        sum(bool(record["description_identifiers"]) for record in records),
        "Models whose source descriptions contain a recognized DOI, PMID, or PMCID.",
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
        "Pairs with publication-title string similarity of at least 80%; year conflicts remain visible and require manual review.",
    )
    add(
        "description_title_mention_pairs",
        len(description_title_rows),
        "Pairs where one model description contains the other record's normalized publication title.",
    )
    add(
        "model_name_token_overlap_pairs",
        len(model_name_rows),
        "Weak leads sharing at least one infrequent token from model names; inspect before drawing conclusions.",
    )
    add(
        "reaction_signature_overlap_pairs",
        len(reaction_signature_rows),
        "Pairs sharing one or more exact normalized reaction-participant signatures; overlap alone does not establish identity.",
    )
    add(
        "identical_raw_sbml_hash_pairs",
        len(identical_hash_rows),
        "Cross-database pairs with matching raw SBML SHA256 values.",
    )
    add(
        "all_cross_database_candidate_pairs",
        len(pair_rows),
        "Unique cross-database pairs found by publication identifiers/titles, description citations, reaction signatures, model-name tokens, or raw SBML hashes; not a count of unique publications or confirmed duplicates.",
    )
    return summary


def make_database_pair_summary(pair_rows):
    grouped = defaultdict(list)
    for row in pair_rows:
        key = tuple(sorted((row["database_a"], row["database_b"])))
        grouped[key].append(row)

    databases = sorted({
        *DATABASE_INPUTS.keys(),
        *(database for row in pair_rows for database in (
            row["database_a"], row["database_b"]
        )),
    })
    rows = []
    for database_a, database_b in combinations(databases, 2):
        pair_group = grouped.get((database_a, database_b), [])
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
            if set(row["match_methods"].split("; ")).intersection({
                "near_title_candidate",
                "near_title_year_conflict",
            })
        ]
        description_title = [
            row for row in pair_group
            if "description_title_mention" in row["match_methods"].split("; ")
        ]
        model_name = [
            row for row in pair_group
            if "shared_model_name_token" in row["match_methods"].split("; ")
        ]
        reaction_signature = [
            row for row in pair_group
            if "shared_reaction_signature" in row["match_methods"].split("; ")
        ]
        models = {
            (row[f"database_{side}"], row[f"model_id_{side}"])
            for row in pair_group
            for side in ("a", "b")
        }
        rows.append({
            "database_a": database_a,
            "database_b": database_b,
            "total_candidate_pairs": len(pair_group),
            "shared_identifier_pairs": len(direct),
            "exact_title_and_year_pairs": len(exact),
            "title_review_pairs": len(title_review),
            "description_title_mention_pairs": len(description_title),
            "model_name_token_overlap_pairs": len(model_name),
            "reaction_signature_overlap_pairs": len(reaction_signature),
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
        is_automatic = candidate_decision in AUTOMATIC_IDENTITY_DECISIONS
        candidate_row = {
            "database_a": pair[0][0],
            "model_id_a": pair[0][1],
            "database_b": pair[1][0],
            "model_id_b": pair[1][1],
            "identity_decision": candidate_decision,
            "canonical_model_key": "",
            "reviewer": "automatic" if is_automatic else "",
            "review_notes": (
                candidate.get("automatic_identity_rationale", "")
                if is_automatic
                else ""
            ),
        }
        existing = decisions_by_pair.get(pair)
        if existing is None:
            decisions_by_pair[pair] = candidate_row
        elif (
            existing["identity_decision"] == "unreviewed"
            and is_automatic
        ):
            decisions_by_pair[pair] = {**existing, **candidate_row}
        elif (
            existing["identity_decision"] in AUTOMATIC_IDENTITY_DECISIONS
            and existing["reviewer"] == "automatic"
        ):
            if is_automatic:
                decisions_by_pair[pair] = {**existing, **candidate_row}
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
        elif (
            counts["probable_same_model"]
            or counts["potentially_similar"]
            or counts["unreviewed"]
            or counts["uncertain"]
        ):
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
            "potentially_similar_candidate_pairs": counts["potentially_similar"],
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
                or group["potentially_similar_candidate_pairs"]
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
    add_description_title_matches(records, pair_evidence)
    add_model_name_token_matches(records, pair_evidence)
    add_reaction_signature_matches(records, pair_evidence)
    add_sbml_hash_matches(records, pair_evidence)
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
        f"{sum(row['identity_decision'] == 'potentially_similar' for row in decision_rows):,} "
        "potentially similar; "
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
