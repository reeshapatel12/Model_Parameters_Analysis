"""
Comprehensive cross-database model matching with deep publication analysis.

This module performs thorough matching across all database combinations,
including:
- Exact identifier matches (DOI, PMID, etc.)
- Publication metadata matching (title, year, authors)
- Description and citation analysis
- Model structure comparison
- Citation text extraction and cross-referencing
- Multi-database similarity scoring

Marks models as potentially similar even with slight connections.
"""

import csv
import re
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path
from urllib.parse import unquote, urlparse
import json
import logging

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Enhanced regex patterns for publication and citation extraction
DOI_PATTERN = re.compile(r"10\.\d{4,9}/[^\s<>\"'{}\[\]|\\^`]+", re.IGNORECASE)
PMID_PATTERN = re.compile(
    r"\b(?:pmid|pubmed(?:\s+id)?)\s*[:=]?\s*(\d{4,10})\b",
    re.IGNORECASE,
)
PMID_URL_PATTERN = re.compile(
    r"pubmed\.ncbi\.nlm\.nih\.gov/(\d{4,10})", re.IGNORECASE
)
PMCID_PATTERN = re.compile(r"\bPMC\d{4,12}\b", re.IGNORECASE)
ARXIV_PATTERN = re.compile(r"arxiv\.org/abs/(\d{4}\.\d{4,5})", re.IGNORECASE)
GITHUB_PATTERN = re.compile(r"github\.com/([^\s/]+/[^\s/]+)", re.IGNORECASE)
ZENODO_PATTERN = re.compile(r"zenodo\.org/(?:record/)?(\d+)", re.IGNORECASE)
FIGSHARE_PATTERN = re.compile(r"figshare\.com/.*?(\d{4,10})", re.IGNORECASE)
YEAR_PATTERN = re.compile(r"\b(?:18|19|20)\d{2}\b")

# Citation extraction patterns
CITATION_PATTERNS = {
    "journal_article": re.compile(
        r"(?:in\s+|published\s+in\s+|from\s+)?([A-Z][^,\.;:]{20,100}?)(?:\s*,\s*|\.)"
        r"(?:\s*(?:vol|volume|v)\s*\.?\s*\d+)?.*?(?:pp?\s*\.?\s*)?\d+",
        re.IGNORECASE
    ),
    "author_names": re.compile(
        r"(?:^|,|;|\s)([A-Z][a-z]+(?:\s+[A-Z]\.?)*(?:\s+et\s+al\.?)?)"
        r"(?:\s*,\s*|\s+and\s+|;)",
        re.IGNORECASE
    ),
    "url_reference": re.compile(
        r"https?://(?:www\.)?([a-z0-9.-]+\.[a-z]{2,})/([^\s]+)",
        re.IGNORECASE
    ),
}

# Strong similarity thresholds
STRONG_SIMILARITY_THRESHOLD = 0.85
MODERATE_SIMILARITY_THRESHOLD = 0.70
WEAK_SIMILARITY_THRESHOLD = 0.50

# Database connection indicators
DATABASE_CONNECTION_KEYWORDS = {
    "exported", "imported", "converted", "translated",
    "derived from", "based on", "implementation of",
    "re-implementation", "reimplementation",
    "curated version", "version of", "adaptation",
}

class PublicationExtractor:
    """Extract and normalize publication information from model metadata."""

    @staticmethod
    def extract_identifiers(*values):
        """Extract all publication identifiers from values."""
        text = unquote(" ".join(
            " ".join((value or "").split()).strip()
            for value in values
            if value
        ))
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

        for match in ARXIV_PATTERN.finditer(text):
            if "arxiv" not in identifiers:
                identifiers["arxiv"] = match.group(1)

        for match in ZENODO_PATTERN.finditer(text):
            if "zenodo" not in identifiers:
                identifiers["zenodo"] = match.group(1)

        for match in FIGSHARE_PATTERN.finditer(text):
            if "figshare" not in identifiers:
                identifiers["figshare"] = match.group(1)

        return identifiers

    @staticmethod
    def extract_citations(description):
        """Extract potential citations from description text."""
        citations = {}
        description = " ".join((description or "").split()).strip()

        # Look for journal articles
        journal_matches = CITATION_PATTERNS["journal_article"].findall(description)
        if journal_matches:
            citations["journal_mentions"] = list(set(journal_matches[:3]))

        # Extract URLs
        url_matches = CITATION_PATTERNS["url_reference"].findall(description)
        if url_matches:
            citations["referenced_domains"] = list(set(
                domain for domain, _ in url_matches[:5]
            ))

        return citations

    @staticmethod
    def normalize_title(value):
        """Normalize publication title for comparison."""
        value = unicodedata.normalize("NFKD", " ".join((value or "").split()).strip()).casefold()
        value = "".join(char for char in value if not unicodedata.combining(char))
        return " ".join(re.findall(r"[a-z0-9]+", value))

    @staticmethod
    def normalize_year(value):
        """Extract year from text."""
        match = YEAR_PATTERN.search(" ".join((value or "").split()).strip())
        return match.group(0) if match else ""

    @staticmethod
    def extract_author_initials(value):
        """Extract author initials for author-based matching."""
        value = " ".join((value or "").split()).strip()
        # Simple extraction of initials like "J.D. Smith" or "Smith, J.D."
        initials = set(re.findall(r"\b[A-Z]\.(?:\s*[A-Z]\.)*", value))
        return initials


class ModelMatcher:
    """Match models across databases based on multiple criteria."""

    def __init__(self):
        self.publication_extractor = PublicationExtractor()
        self.match_evidence = defaultdict(lambda: {
            "methods": set(),
            "scores": {},
            "evidence": [],
        })

    def compare_identifiers(self, identifiers_a, identifiers_b):
        """Score identifier matches between models."""
        common_ids = set(identifiers_a.keys()) & set(identifiers_b.keys())
        if not common_ids:
            return 0.0, []

        perfect_matches = []
        for id_type in common_ids:
            if identifiers_a[id_type] == identifiers_b[id_type]:
                perfect_matches.append(id_type)

        score = 100.0 if perfect_matches else 0.0
        evidence = [f"Shared {id_type}: {identifiers_a[id_type]}"
                   for id_type in perfect_matches]

        return score, evidence

    def compare_titles(self, title_a, title_b):
        """Compare publication titles."""
        if not title_a or not title_b:
            return 0.0, []

        norm_a = self.publication_extractor.normalize_title(title_a)
        norm_b = self.publication_extractor.normalize_title(title_b)

        if not norm_a or not norm_b:
            return 0.0, []

        if norm_a == norm_b:
            return 100.0, ["Exact title match"]

        similarity = SequenceMatcher(None, norm_a, norm_b, autojunk=False).ratio()
        score = round(100 * similarity, 1)

        if score >= STRONG_SIMILARITY_THRESHOLD * 100:
            return score, [f"Strong title similarity ({score}%)"]
        elif score >= MODERATE_SIMILARITY_THRESHOLD * 100:
            return score, [f"Moderate title similarity ({score}%)"]
        elif score >= WEAK_SIMILARITY_THRESHOLD * 100:
            return score, [f"Weak title similarity ({score}%)"]

        return score, []

    def compare_years(self, year_a, year_b):
        """Compare publication years."""
        if not year_a or not year_b:
            return 0.0, []

        if year_a == year_b:
            return 100.0, [f"Exact year match ({year_a})"]

        try:
            diff = abs(int(year_a) - int(year_b))
            if diff <= 1:
                return 80.0, [f"Year match within 1 year ({year_a} vs {year_b})"]
            elif diff <= 2:
                return 50.0, [f"Year match within 2 years ({year_a} vs {year_b})"]
        except (ValueError, TypeError):
            pass

        return 0.0, []

    def compare_model_structures(self, structure_a, structure_b):
        """Compare model structure evidence."""
        if not structure_a or not structure_b:
            return 0.0, []

        # Parse structure strings
        def parse_structure(structure_str):
            counts = {}
            for item in (structure_str or "").split(";"):
                item = " ".join((item or "").split()).strip()
                if "=" in item:
                    key, val = item.split("=", 1)
                    try:
                        counts[key.strip()] = int(val.strip())
                    except ValueError:
                        pass
            return counts

        counts_a = parse_structure(structure_a)
        counts_b = parse_structure(structure_b)

        if not counts_a or not counts_b:
            return 0.0, []

        # Compare key metrics
        common_keys = set(counts_a.keys()) & set(counts_b.keys())
        if not common_keys:
            return 0.0, []

        matches = sum(
            1 for key in common_keys
            if counts_a[key] == counts_b[key]
        )

        score = round(100 * matches / len(common_keys), 1)
        evidence = [f"Structure match: {matches}/{len(common_keys)} fields"]

        return score, evidence

    def check_database_connection_indicators(self, model_a, model_b):
        """Check if descriptions indicate a connection between models."""
        evidence = []

        for indicator in DATABASE_CONNECTION_KEYWORDS:
            if indicator in (model_a.get("description", "") or "").lower():
                evidence.append(f"Found '{indicator}' in model A description")
            if indicator in (model_b.get("description", "") or "").lower():
                evidence.append(f"Found '{indicator}' in model B description")

        return 50.0 if evidence else 0.0, evidence

    def find_model_matches(self, models_by_database):
        """Find all potential model matches across databases."""
        all_matches = []

        # Get all database pairs
        databases = list(models_by_database.keys())
        for i, db_a in enumerate(databases):
            for db_b in databases[i+1:]:
                models_a = models_by_database[db_a]
                models_b = models_by_database[db_b]

                # Compare each model pair
                for model_a in models_a:
                    for model_b in models_b:
                        match_result = self.match_models(
                            model_a, model_b, db_a, db_b
                        )
                        if match_result:
                            all_matches.append(match_result)

        return all_matches

    def match_models(self, model_a, model_b, database_a, database_b):
        """Match two models and return comprehensive evidence."""
        overall_score = 0.0
        evidence = []
        methods = set()

        # 1. Identifier matching
        ids_a = self.publication_extractor.extract_identifiers(
            model_a.get("publication_id", ""),
            model_a.get("doi", ""),
            model_a.get("publication_url", ""),
        )
        ids_b = self.publication_extractor.extract_identifiers(
            model_b.get("publication_id", ""),
            model_b.get("doi", ""),
            model_b.get("publication_url", ""),
        )

        id_score, id_evidence = self.compare_identifiers(ids_a, ids_b)
        if id_score > 0:
            overall_score = max(overall_score, id_score)
            evidence.extend(id_evidence)
            methods.add("shared_identifiers")

        # 2. Publication title matching
        title_score, title_evidence = self.compare_titles(
            model_a.get("publication_title", ""),
            model_b.get("publication_title", ""),
        )
        if title_evidence:
            overall_score = max(overall_score, title_score)
            evidence.extend(title_evidence)
            methods.add("title_matching")

        # 3. Year matching
        year_score, year_evidence = self.compare_years(
            model_a.get("publication_year", ""),
            model_b.get("publication_year", ""),
        )
        if year_evidence:
            evidence.extend(year_evidence)
            methods.add("year_matching")

        # 4. Model structure comparison
        struct_score, struct_evidence = self.compare_model_structures(
            model_a.get("model_structure_evidence", ""),
            model_b.get("model_structure_evidence", ""),
        )
        if struct_evidence:
            evidence.extend(struct_evidence)
            methods.add("structure_matching")

        # 5. Database connection indicators
        conn_score, conn_evidence = self.check_database_connection_indicators(
            model_a, model_b
        )
        if conn_evidence:
            overall_score = max(overall_score, min(overall_score + 10, 100))
            evidence.extend(conn_evidence)
            methods.add("database_connection_indicators")

        # 6. Description citation analysis
        citations_a = self.publication_extractor.extract_citations(
            model_a.get("description", "")
        )
        citations_b = self.publication_extractor.extract_citations(
            model_b.get("description", "")
        )

        if citations_a and citations_b:
            if (citations_a.get("journal_mentions") and
                citations_b.get("journal_mentions")):
                shared_journals = (
                    set(citations_a["journal_mentions"]) &
                    set(citations_b["journal_mentions"])
                )
                if shared_journals:
                    overall_score = max(overall_score, 40.0)
                    evidence.append(f"Shared journal mentions: {shared_journals}")
                    methods.add("shared_journal_mentions")

        # Only return if there's some evidence of connection
        if overall_score > 0 or evidence:
            # Even weak connections should be marked as "potentially similar"
            if overall_score == 0 and evidence:
                overall_score = 25.0  # Weak connection

            return {
                "database_a": database_a,
                "model_id_a": model_a.get("model_id", ""),
                "model_name_a": model_a.get("model_name", ""),
                "database_b": database_b,
                "model_id_b": model_b.get("model_id", ""),
                "model_name_b": model_b.get("model_name", ""),
                "overall_similarity_score": overall_score,
                "matching_methods": list(methods),
                "evidence": evidence,
                "publication_title_a": model_a.get("publication_title", ""),
                "publication_title_b": model_b.get("publication_title", ""),
                "publication_year_a": model_a.get("publication_year", ""),
                "publication_year_b": model_b.get("publication_year", ""),
                "publication_ids_a": model_a.get("publication_id", ""),
                "publication_ids_b": model_b.get("publication_id", ""),
                "model_structure_a": model_a.get("model_structure_evidence", ""),
                "model_structure_b": model_b.get("model_structure_evidence", ""),
                "similarity_category": self.categorize_similarity(overall_score),
            }

        return None

    @staticmethod
    def categorize_similarity(score):
        """Categorize similarity score."""
        if score >= 90:
            return "likely_same_model"
        elif score >= 75:
            return "probable_same_model"
        elif score >= 50:
            return "potentially_similar"
        else:
            return "weak_connection"


class CrossDatabaseAnalyzer:
    """Main analyzer for cross-database matching."""

    def __init__(self, data_root=DATA):
        self.data_root = data_root
        self.matcher = ModelMatcher()
        self.publication_extractor = PublicationExtractor()

    def load_all_models(self):
        """Load models from all databases."""
        models_by_database = {}

        # Define database sources
        sources = {
            "BioModels (Curated)": self.data_root / "curated" / "raw" / "models_metadata.csv",
            "CellML (Physiome)": self.data_root / "physiome" / "raw" / "models_metadata.csv",
            "JWS Online": self.data_root / "jws" / "online_model_metadata.csv",
            "VCell": self.data_root / "vcell" / "raw" / "models_metadata.csv",
        }

        for database_name, path in sources.items():
            if path.exists():
                try:
                    models = self._load_models_from_csv(path)
                    models_by_database[database_name] = models
                    logger.info(f"Loaded {len(models)} models from {database_name}")
                except Exception as e:
                    logger.error(f"Error loading {database_name}: {e}")

        return models_by_database

    @staticmethod
    def _load_models_from_csv(path):
        """Load models from a CSV file."""
        models = []
        with path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("model_id"):
                    models.append(row)
        return models

    def run_comprehensive_analysis(self, output_path=None):
        """Run comprehensive cross-database analysis."""
        logger.info("Loading all models...")
        models_by_database = self.load_all_models()

        logger.info("Finding model matches...")
        all_matches = self.matcher.find_model_matches(models_by_database)

        # Sort by similarity score
        all_matches.sort(
            key=lambda x: x["overall_similarity_score"],
            reverse=True
        )

        logger.info(f"Found {len(all_matches)} potential matches")

        if output_path:
            self._save_matches(all_matches, output_path)

        return all_matches

    @staticmethod
    def _save_matches(matches, output_path):
        """Save matches to CSV file."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if not matches:
            logger.warning("No matches to save")
            return

        # Flatten evidence lists for CSV
        for match in matches:
            match["evidence"] = "; ".join(match.get("evidence", []))
            match["matching_methods"] = "; ".join(match.get("matching_methods", []))

        with output_path.open("w", newline="", encoding="utf-8") as f:
            fieldnames = list(matches[0].keys())
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(matches)

        logger.info(f"Saved {len(matches)} matches to {output_path}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Comprehensive cross-database model matching analysis"
    )
    parser.add_argument(
        "--output",
        default=str(DATA / "analysis" / "comprehensive_cross_database_matches.csv"),
        help="Output CSV file path"
    )
    parser.add_argument(
        "--data-root",
        default=str(DATA),
        help="Root data directory"
    )

    args = parser.parse_args()

    analyzer = CrossDatabaseAnalyzer(data_root=Path(args.data_root))
    matches = analyzer.run_comprehensive_analysis(output_path=args.output)

    # Print summary
    categories = Counter(m["similarity_category"] for m in matches)
    print("\n=== Matching Summary ===")
    for category, count in categories.most_common():
        print(f"{category}: {count}")
    print(f"\nTotal potential matches: {len(matches)}")
