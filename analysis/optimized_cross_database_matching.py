"""
Optimized cross-database model matching with smart filtering.

Uses publication identifiers and titles as primary filter to reduce
computation while still finding all important matches.
"""

import csv
import re
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path
from urllib.parse import unquote
import logging

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Regex patterns for identifiers and citations
DOI_PATTERN = re.compile(r"10\.\d{4,9}/[^\s<>\"'{}\[\]|\\^`]+", re.IGNORECASE)
PMID_PATTERN = re.compile(r"\b(?:pmid|pubmed(?:\s+id)?)\s*[:=]?\s*(\d{4,10})\b", re.IGNORECASE)
PMID_URL_PATTERN = re.compile(r"pubmed\.ncbi\.nlm\.nih\.gov/(\d{4,10})", re.IGNORECASE)
PMCID_PATTERN = re.compile(r"\bPMC\d{4,12}\b", re.IGNORECASE)
YEAR_PATTERN = re.compile(r"\b(?:18|19|20)\d{2}\b")

class OptimizedModelMatcher:
    """Optimized matcher using indexing to reduce comparisons."""

    def __init__(self):
        self.models_by_database = {}
        self.identifier_index = defaultdict(list)
        self.title_index = defaultdict(list)
        self.year_index = defaultdict(list)

    @staticmethod
    def extract_identifiers(*values):
        """Extract publication identifiers."""
        text = unquote(" ".join(" ".join((v or "").split()).strip() for v in values))
        identifiers = {}

        for match in DOI_PATTERN.finditer(text):
            doi = match.group(0).casefold().rstrip(".,;:)]}>")
            if doi and "doi" not in identifiers:
                identifiers["doi"] = doi

        for match in PMID_PATTERN.finditer(text):
            if "pmid" not in identifiers:
                identifiers["pmid"] = match.group(1)

        for match in PMID_URL_PATTERN.finditer(text):
            if "pmid" not in identifiers:
                identifiers["pmid"] = match.group(1)

        for match in PMCID_PATTERN.finditer(text):
            if "pmcid" not in identifiers:
                identifiers["pmcid"] = match.group(0).upper()

        return identifiers

    @staticmethod
    def normalize_title(value):
        """Normalize publication title."""
        value = unicodedata.normalize("NFKD", " ".join((value or "").split()).strip()).casefold()
        value = "".join(c for c in value if not unicodedata.combining(c))
        return " ".join(re.findall(r"[a-z0-9]+", value))

    @staticmethod
    def normalize_year(value):
        """Extract year."""
        match = YEAR_PATTERN.search(" ".join((value or "").split()).strip())
        return match.group(0) if match else ""

    def build_indices(self, models_by_database):
        """Build indices to speed up matching."""
        logger.info("Building search indices...")
        self.models_by_database = models_by_database

        for database, models in models_by_database.items():
            for model in models:
                model_key = (database, model.get("model_id", ""))

                # Index by identifiers
                ids = self.extract_identifiers(
                    model.get("publication_id", ""),
                    model.get("doi", ""),
                )
                for id_type, id_value in ids.items():
                    self.identifier_index[(id_type, id_value)].append(model_key)

                # Index by title
                title = self.normalize_title(model.get("publication_title", ""))
                if title:
                    self.title_index[title].append(model_key)

                # Index by year
                year = self.normalize_year(model.get("publication_year", ""))
                if year:
                    self.year_index[year].append(model_key)

        logger.info(f"Built indices: {len(self.identifier_index)} identifier groups, "
                    f"{len(self.title_index)} title groups, {len(self.year_index)} year groups")

    def find_candidate_pairs_smart(self):
        """Find candidate pairs using indices (much faster)."""
        logger.info("Finding candidate pairs using indices...")
        candidates = set()

        # Identifier-based candidates
        for (id_type, id_value), models in self.identifier_index.items():
            if len(models) >= 2:
                databases = {db for db, _ in models}
                if len(databases) >= 2:
                    for m1, m2 in combinations(models, 2):
                        if m1[0] != m2[0]:
                            pair = tuple(sorted([m1, m2]))
                            candidates.add(pair)

        # Title-based candidates
        for title, models in self.title_index.items():
            if len(models) >= 2 and len(title.split()) >= 4:
                databases = {db for db, _ in models}
                if len(databases) >= 2:
                    for m1, m2 in combinations(models, 2):
                        if m1[0] != m2[0]:
                            pair = tuple(sorted([m1, m2]))
                            candidates.add(pair)

        # Year-based candidates (combined with title)
        for year, models in self.year_index.items():
            if len(models) >= 2:
                for title, title_models in self.title_index.items():
                    if title and len(title.split()) >= 3:
                        candidates_this_year = [
                            m for m in models
                            if m in [t for t in title_models if self.get_year(t) == year]
                        ]
                        if len(candidates_this_year) >= 2:
                            databases = {db for db, _ in candidates_this_year}
                            if len(databases) >= 2:
                                for m1, m2 in combinations(candidates_this_year, 2):
                                    if m1[0] != m2[0]:
                                        pair = tuple(sorted([m1, m2]))
                                        candidates.add(pair)

        logger.info(f"Found {len(candidates)} candidate pairs to compare")
        return candidates

    def get_year(self, model_key):
        """Get year for a model."""
        db, model_id = model_key
        for model in self.models_by_database.get(db, []):
            if model.get("model_id") == model_id:
                return self.normalize_year(model.get("publication_year", ""))
        return ""

    def compare_pair(self, model_key_a, model_key_b):
        """Compare a pair of models."""
        db_a, model_id_a = model_key_a
        db_b, model_id_b = model_key_b

        model_a = next(
            (m for m in self.models_by_database[db_a] if m.get("model_id") == model_id_a),
            None
        )
        model_b = next(
            (m for m in self.models_by_database[db_b] if m.get("model_id") == model_id_b),
            None
        )

        if not model_a or not model_b:
            return None

        evidence = []
        methods = set()
        score = 0.0

        # Check identifiers
        ids_a = self.extract_identifiers(model_a.get("publication_id", ""))
        ids_b = self.extract_identifiers(model_b.get("publication_id", ""))
        common_ids = set(ids_a.keys()) & set(ids_b.keys())
        for id_type in common_ids:
            if ids_a[id_type] == ids_b[id_type]:
                evidence.append(f"Shared {id_type}")
                methods.add("shared_identifiers")
                score = 100.0

        # Check titles
        title_a = self.normalize_title(model_a.get("publication_title", ""))
        title_b = self.normalize_title(model_b.get("publication_title", ""))
        if title_a and title_b:
            if title_a == title_b:
                evidence.append("Exact title match")
                methods.add("exact_title_match")
                if score < 100.0:
                    score = 95.0
            else:
                similarity = SequenceMatcher(None, title_a, title_b, autojunk=False).ratio()
                if similarity >= 0.85:
                    evidence.append(f"Strong title similarity ({round(100*similarity, 1)}%)")
                    methods.add("title_similarity")
                    score = max(score, 80.0)

        # Check years
        year_a = self.normalize_year(model_a.get("publication_year", ""))
        year_b = self.normalize_year(model_b.get("publication_year", ""))
        if year_a and year_b:
            if year_a == year_b:
                evidence.append(f"Year match ({year_a})")
                methods.add("year_match")
            elif abs(int(year_a) - int(year_b)) <= 1:
                evidence.append(f"Year within 1 year ({year_a} vs {year_b})")
                methods.add("year_similar")

        if not evidence:
            return None

        return {
            "database_a": db_a,
            "model_id_a": model_id_a,
            "model_name_a": model_a.get("model_name", model_id_a),
            "database_b": db_b,
            "model_id_b": model_id_b,
            "model_name_b": model_b.get("model_name", model_id_b),
            "publication_title_a": model_a.get("publication_title", ""),
            "publication_title_b": model_b.get("publication_title", ""),
            "publication_year_a": model_a.get("publication_year", ""),
            "publication_year_b": model_b.get("publication_year", ""),
            "publication_id_a": model_a.get("publication_id", ""),
            "publication_id_b": model_b.get("publication_id", ""),
            "similarity_score": score,
            "methods": list(methods),
            "evidence": evidence,
            "category": self._categorize(score),
        }

    @staticmethod
    def _categorize(score):
        """Categorize by score."""
        if score >= 95:
            return "likely_same_model"
        elif score >= 80:
            return "probable_same_model"
        elif score >= 50:
            return "potentially_similar"
        else:
            return "weak_connection"

    def run_analysis(self, models_by_database):
        """Run optimized analysis."""
        self.build_indices(models_by_database)
        candidates = self.find_candidate_pairs_smart()

        logger.info(f"Comparing {len(candidates)} candidate pairs...")
        matches = []
        for i, (model_a, model_b) in enumerate(candidates):
            if (i + 1) % 10000 == 0:
                logger.info(f"Processed {i+1}/{len(candidates)} pairs...")

            result = self.compare_pair(model_a, model_b)
            if result:
                matches.append(result)

        matches.sort(key=lambda x: x["similarity_score"], reverse=True)
        logger.info(f"Found {len(matches)} matches")
        return matches


class OptimizedAnalyzer:
    """Optimized cross-database analyzer."""

    def __init__(self, data_root=DATA):
        self.data_root = data_root

    def load_all_models(self):
        """Load models from all databases."""
        models_by_database = {}
        sources = {
            "BioModels (Curated)": self.data_root / "curated" / "raw" / "models_metadata.csv",
            "CellML (Physiome)": self.data_root / "physiome" / "raw" / "models_metadata.csv",
            "JWS Online": self.data_root / "jws" / "online_model_metadata.csv",
            "VCell": self.data_root / "vcell" / "raw" / "models_metadata.csv",
        }

        for database_name, path in sources.items():
            if path.exists():
                try:
                    models = []
                    with path.open(newline="", encoding="utf-8-sig") as f:
                        for row in csv.DictReader(f):
                            if row.get("model_id"):
                                models.append(row)
                    models_by_database[database_name] = models
                    logger.info(f"Loaded {len(models)} models from {database_name}")
                except Exception as e:
                    logger.error(f"Error loading {database_name}: {e}")

        return models_by_database

    def run(self, output_path=None):
        """Run optimized analysis."""
        logger.info("Loading models...")
        models = self.load_all_models()

        logger.info("Running optimized matching...")
        matcher = OptimizedModelMatcher()
        matches = matcher.run_analysis(models)

        if output_path:
            self._save_matches(matches, output_path)

        return matches

    @staticmethod
    def _save_matches(matches, output_path):
        """Save matches to CSV."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if not matches:
            logger.warning("No matches to save")
            return

        for match in matches:
            match["evidence"] = "; ".join(match.get("evidence", []))
            match["methods"] = "; ".join(match.get("methods", []))

        with output_path.open("w", newline="", encoding="utf-8") as f:
            fieldnames = list(matches[0].keys())
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(matches)

        logger.info(f"Saved {len(matches)} matches to {output_path}")


if __name__ == "__main__":
    import sys
    
    data_root = Path(__file__).resolve().parents[1] / "data"
    output_file = data_root / "analysis" / "optimized_cross_database_matches.csv"

    analyzer = OptimizedAnalyzer(data_root=data_root)
    matches = analyzer.run(output_path=output_file)

    # Print summary
    categories = Counter(m["category"] for m in matches)
    print("\n" + "=" * 80)
    print("OPTIMIZED MATCHING RESULTS")
    print("=" * 80)
    print(f"Total matches found: {len(matches)}\n")
    for category, count in categories.most_common():
        pct = round(100 * count / len(matches), 1) if matches else 0
        print(f"{category}: {count} ({pct}%)")
    
    print(f"\nResults saved to: {output_file}")
