"""
Enhanced publication analysis with deep citation extraction.

This module performs detailed analysis of publications and citations
across model databases, extracting:
- Journal information
- Author names and initials
- Citation text from model descriptions
- URLs and repository references
- Repository indicators (GitHub, Zenodo, etc.)
"""

import csv
import re
from pathlib import Path
from collections import Counter, defaultdict
import json

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# Enhanced patterns for citation extraction
CITATION_PATTERNS = {
    "doi": re.compile(r"10\.\d{4,9}/[^\s<>\"'{}\[\]|\\^`]+", re.IGNORECASE),
    "pmid": re.compile(r"\b(?:pmid|pubmed\s+id?)\s*[:=]?\s*(\d{4,10})\b", re.IGNORECASE),
    "journal": re.compile(
        r"(?:in\s+|journal:\s*|published in\s+)?([A-Z][a-z]*\s+(?:[A-Z][a-z]*\s+)*(?:Journal|Review))",
        re.IGNORECASE
    ),
    "authors": re.compile(
        r"(?:^|,|and\s+)([A-Z][a-z]+\s+[A-Z]\.?(?:\s+[A-Z]\.?)*)",
    ),
    "github": re.compile(r"github\.com/([a-z0-9-]+/[a-z0-9-_.]+)", re.IGNORECASE),
    "zenodo": re.compile(r"zenodo\.org/(?:record/)?(\d+)", re.IGNORECASE),
    "figshare": re.compile(r"figshare\.com/.*?(\d{7,})", re.IGNORECASE),
}


class PublicationAnalyzer:
    """Analyze publications and citations in model databases."""

    def __init__(self, data_root=DATA):
        self.data_root = data_root
        self.publications = defaultdict(lambda: {
            "models": [],
            "databases": set(),
            "authors": set(),
            "repositories": set(),
            "keywords": set(),
        })

    def load_all_models(self):
        """Load models from all databases."""
        models = []
        sources = {
            "BioModels (Curated)": self.data_root / "curated" / "raw" / "models_metadata.csv",
            "CellML (Physiome)": self.data_root / "physiome" / "raw" / "models_metadata.csv",
            "JWS Online": self.data_root / "jws" / "online_model_metadata.csv",
            "VCell": self.data_root / "vcell" / "raw" / "models_metadata.csv",
        }

        for database_name, path in sources.items():
            if path.exists():
                try:
                    with path.open(newline="", encoding="utf-8-sig") as f:
                        for row in csv.DictReader(f):
                            if row.get("model_id"):
                                row["database"] = database_name
                                models.append(row)
                except Exception as e:
                    print(f"Error loading {database_name}: {e}")

        return models

    def extract_repositories(self, text):
        """Extract repository information."""
        repos = {}
        for name, pattern in [("github", CITATION_PATTERNS["github"]),
                               ("zenodo", CITATION_PATTERNS["zenodo"]),
                               ("figshare", CITATION_PATTERNS["figshare"])]:
            matches = pattern.findall(text or "")
            if matches:
                repos[name] = matches[:2]  # Keep top 2
        return repos

    def extract_authors(self, text):
        """Extract author names."""
        if not text:
            return []
        matches = CITATION_PATTERNS["authors"].findall(text)
        return list(set(matches))[:5]  # Keep top 5 unique authors

    def extract_identifiers(self, *texts):
        """Extract publication identifiers."""
        ids = {}
        full_text = " ".join(str(t) for t in texts if t)

        for match in CITATION_PATTERNS["doi"].finditer(full_text):
            if "doi" not in ids:
                ids["doi"] = match.group(0).casefold().rstrip(".,;:)]}>")

        for match in CITATION_PATTERNS["pmid"].finditer(full_text):
            if "pmid" not in ids:
                ids["pmid"] = match.group(1)

        return ids

    def analyze_publications(self):
        """Analyze publications across all models."""
        print("Loading models...")
        models = self.load_all_models()
        print(f"Loaded {len(models)} models from 4 databases\n")

        print("Analyzing publications...")
        for model in models:
            pub_title = (model.get("publication_title") or "").strip()
            if not pub_title:
                continue

            # Extract identifiers
            ids = self.extract_identifiers(
                model.get("publication_id"),
                model.get("doi"),
                model.get("citation"),
                model.get("description"),
            )

            # Extract authors
            authors = self.extract_authors(model.get("authors"))

            # Extract repositories
            repos = self.extract_repositories(
                model.get("description") or ""
            )

            # Store publication info
            pub_key = pub_title[:100]  # Normalize key
            self.publications[pub_key]["models"].append(
                f"{model['database']}:{model['model_id']}"
            )
            self.publications[pub_key]["databases"].add(model["database"])
            self.publications[pub_key]["authors"].update(authors)
            for repo_type, repo_list in repos.items():
                self.publications[pub_key]["repositories"].update(repo_list)

        return self.publications

    def find_cross_database_publications(self):
        """Find publications with models across multiple databases."""
        cross_db_pubs = []
        for pub_title, info in self.publications.items():
            if len(info["databases"]) >= 2:
                cross_db_pubs.append({
                    "publication_title": pub_title,
                    "model_count": len(info["models"]),
                    "database_count": len(info["databases"]),
                    "databases": sorted(list(info["databases"])),
                    "models": info["models"],
                    "authors": sorted(list(info["authors"])),
                    "repositories": sorted(list(info["repositories"])),
                })

        # Sort by model count
        cross_db_pubs.sort(key=lambda x: -x["model_count"])
        return cross_db_pubs

    def print_summary(self):
        """Print analysis summary."""
        print("\n" + "=" * 80)
        print("PUBLICATION ANALYSIS SUMMARY")
        print("=" * 80)

        print(f"\nTotal publications with models: {len(self.publications)}")

        cross_db = self.find_cross_database_publications()
        print(f"Publications appearing in multiple databases: {len(cross_db)}\n")

        # Database coverage
        db_counts = Counter()
        for info in self.publications.values():
            for db in info["databases"]:
                db_counts[db] += 1

        print("Publications per database:")
        for db, count in sorted(db_counts.items(), key=lambda x: -x[1]):
            print(f"  {db}: {count}")

        # Most represented publications
        print(f"\nTop 20 publications by model count:")
        sorted_pubs = sorted(
            self.publications.items(),
            key=lambda x: -len(x[1]["models"])
        )
        for i, (title, info) in enumerate(sorted_pubs[:20], 1):
            print(f"{i:2}. ({len(info['models'])} models across "
                  f"{len(info['databases'])} DBs) {title[:70]}")

        # Cross-database publications
        if cross_db:
            print(f"\n{len(cross_db)} publications appear in multiple databases:")
            for pub in cross_db[:15]:
                print(f"\n  {pub['publication_title'][:75]}")
                print(f"    Models: {pub['model_count']} across {pub['database_count']} databases")
                print(f"    Databases: {', '.join(pub['databases'])}")
                if pub["authors"]:
                    print(f"    Authors: {', '.join(pub['authors'][:3])}")
                if pub["repositories"]:
                    print(f"    Repositories: {', '.join(pub['repositories'][:2])}")

    def save_analysis(self, output_file):
        """Save analysis to JSON."""
        output_file = Path(output_file)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # Prepare data for JSON serialization
        output_data = {
            "total_publications": len(self.publications),
            "cross_database_publications": len(self.find_cross_database_publications()),
            "publication_details": []
        }

        for pub_title, info in self.publications.items():
            if len(info["databases"]) >= 2:  # Only cross-database pubs
                output_data["publication_details"].append({
                    "title": pub_title,
                    "model_count": len(info["models"]),
                    "database_count": len(info["databases"]),
                    "databases": list(info["databases"]),
                    "model_list": info["models"],
                    "authors": list(info["authors"]),
                    "repositories": list(info["repositories"]),
                })

        # Sort by model count
        output_data["publication_details"].sort(
            key=lambda x: -x["model_count"]
        )

        with output_file.open("w") as f:
            json.dump(output_data, f, indent=2)

        print(f"\nAnalysis saved to: {output_file}")


if __name__ == "__main__":
    output_file = DATA / "analysis" / "publication_analysis.json"

    analyzer = PublicationAnalyzer(data_root=DATA)
    pubs = analyzer.analyze_publications()
    analyzer.print_summary()
    analyzer.save_analysis(output_file)
