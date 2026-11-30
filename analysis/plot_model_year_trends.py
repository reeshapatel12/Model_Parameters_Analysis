"""Plot annual model counts and model-level annotation coverage."""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from global_properties import NEUTRAL_COLOR, database_color


DATA = ROOT / "data"
LEVEL1 = DATA / "level1"
LEVEL2 = DATA / "level2"
OUTPUT = DATA / "figures"

COUNT_SERIES = {
    "BMDB": {"site_submission_date"},
    "CellML (Physiome)": {"PMR source-view file date"},
    "VCDB": {"saved_date (UTC)"},
}
ANNOTATION_SERIES = {
    "BMDB curated": "BMDB curated",
    "CellML (Physiome)": "CellML (Physiome)",
    "VCDB (VCell)": "VCDB (VCell)",
}


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def parse_year(value):
    value = (value or "").strip()
    return int(value) if len(value) == 4 and value.isdigit() else None


def load_annual_model_counts():
    counts = defaultdict(Counter)
    for row in read_csv(LEVEL1 / "year_distributions.csv"):
        year = parse_year(row.get("year"))
        if year is None:
            continue

        database = row.get("database", "")
        basis = row.get("year_basis", "")
        if database == "BMDB":
            if basis != "site_submission_date":
                continue
        elif database in COUNT_SERIES:
            if basis not in COUNT_SERIES[database]:
                continue
        else:
            continue

        counts[database][year] += int(row["models"])

    if not counts:
        raise ValueError("No annual model counts found in data/level1/year_distributions.csv")
    return counts


def load_annotation_years():
    records = read_csv(LEVEL2 / "model_metadata_by_model.csv")
    coverage_rows = read_csv(LEVEL2 / "metadata_coverage.csv")
    assessed_by_database = {
        row["database"]: int(row["models_assessed"])
        for row in coverage_rows
        if row.get("metadata_field") == "model_level_annotations"
        and row.get("models_assessed", "").isdigit()
    }

    annual = defaultdict(lambda: Counter())
    seen_models = set()
    for row in records:
        database = row.get("database", "")
        if database not in ANNOTATION_SERIES:
            continue

        year = parse_year(row.get("model_year"))
        if year is None:
            continue

        model_key = (database, row.get("model_id", ""))
        if model_key in seen_models:
            raise ValueError(f"Duplicate model in annual annotation data: {model_key}")
        seen_models.add(model_key)

        annotation_value = row.get("has_model_level_annotation", "").strip().casefold()
        if annotation_value not in {"true", "false"}:
            raise ValueError(
                f"Invalid annotation status for {model_key}: {annotation_value!r}"
            )
        annual[database][(year, "assessed")] += 1
        if annotation_value == "true":
            annual[database][(year, "annotated")] += 1

    for database in ANNOTATION_SERIES:
        annual_count = sum(
            value for (_, measure), value in annual[database].items()
            if measure == "assessed"
        )
        expected = assessed_by_database.get(database)
        if expected is None:
            raise ValueError(f"No annotation-check coverage row found for {database}")
        if annual_count != expected:
            raise ValueError(
                f"{database} has {annual_count} dated annotation records but "
                f"{expected} models with annotation results; refusing to plot an incomplete annual rate."
            )

    return annual


def full_year_range(*series):
    years = [
        year
        for values in series
        for year in values
    ]
    if not years:
        raise ValueError("No years available for plotting")
    return list(range(min(years), max(years) + 1))


def add_date_basis_note(fig, text):
    fig.text(0.01, 0.01, text, ha="left", va="bottom", fontsize=8, wrap=True)
    fig.tight_layout(rect=(0, 0.06, 1, 1))


def plot_model_distribution(counts, years):
    fig, ax = plt.subplots(figsize=(11, 6))
    for database, label in (
        ("BMDB", "BMDB (all origins)"),
        ("CellML (Physiome)", "CellML (Physiome)"),
        ("VCDB", "VCDB (VCell)"),
    ):
        values = counts.get(database, Counter())
        ax.plot(years, [values[year] for year in years], marker="o",
                linewidth=1.8, markersize=4, label=label,
                color=database_color(database))

    total = Counter()
    for values in counts.values():
        total.update(values)
    ax.plot(years, [total[year] for year in years], color=NEUTRAL_COLOR,
            linestyle="--", linewidth=2.2, marker=".", label="Total (dated inventories)")
    ax.set(title="Models by year and database",
           xlabel="Year", ylabel="Models with an available year")
    tick_years = years[::2]
    if years[-1] not in tick_years:
        tick_years.append(years[-1])
    ax.set_xticks(tick_years)
    ax.set_xticklabels([str(year) for year in tick_years])
    ax.tick_params(axis="x", labelbottom=True)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(ncol=2)
    add_date_basis_note(
        fig,
        "Year basis: dated BMDB site submissions across model origins "
        "(autogenerated records without dates are omitted); "
        "CellML PMR source-view file date; VCell saved_date (UTC). "
        "JWS is omitted because model-year dates are unavailable.",
    )
    fig.savefig(OUTPUT / "model_distribution_by_year.png", dpi=180)
    plt.close(fig)


def plot_annotation_percentages(annual, years):
    fig, ax = plt.subplots(figsize=(11, 6))
    totals = Counter()
    for database, label in ANNOTATION_SERIES.items():
        values = annual[database]
        percentages = []
        for year in years:
            assessed = values[(year, "assessed")]
            annotated = values[(year, "annotated")]
            percentages.append(100 * annotated / assessed if assessed else float("nan"))
            totals[(year, "assessed")] += assessed
            totals[(year, "annotated")] += annotated
        ax.plot(years, percentages, marker="o", linewidth=1.8,
                markersize=4, label=label, color=database_color(database))

    total_percentages = []
    for year in years:
        assessed = totals[(year, "assessed")]
        annotated = totals[(year, "annotated")]
        total_percentages.append(
            100 * annotated / assessed if assessed else float("nan")
        )
    ax.plot(years, total_percentages, color=NEUTRAL_COLOR, linestyle="--",
            linewidth=2.2, marker=".", label="Total (dated models with annotation results)")
    ax.set(title="Percent of models with model-level annotations by year",
           xlabel="Model year", ylabel="Models with annotations (%)",
           ylim=(0, 105))
    tick_years = years[::2]
    if years[-1] not in tick_years:
        tick_years.append(years[-1])
    ax.set_xticks(tick_years)
    ax.set_xticklabels([str(year) for year in tick_years])
    ax.tick_params(axis="x", labelbottom=True)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(ncol=2)
    add_date_basis_note(
        fig,
        "Rates use models with both a date and an annotation result: "
        "BMDB curated models, CellML models with source files, and VCell models. "
        "BMDB uncurated/autogenerated models and JWS are excluded because "
        "matching year-by-year annotation results are unavailable. "
        "CellML years are PMR source-view file dates, not confirmed upload dates.",
    )
    fig.savefig(OUTPUT / "annotation_percentage_by_year.png", dpi=180)
    plt.close(fig)


def plot_annual_annotation_counts(annual, years):
    assessed = Counter()
    annotated = Counter()
    for values in annual.values():
        for (year, measure), count in values.items():
            assessed[year] += count if measure == "assessed" else 0
            annotated[year] += count if measure == "annotated" else 0

    fig, ax = plt.subplots(figsize=(11, 6))
    ax.bar(years, [annotated[year] for year in years],
           label="Models with annotations", color="#3b82a0")
    ax.bar(years, [assessed[year] - annotated[year] for year in years],
           bottom=[annotated[year] for year in years],
           label="No model annotations found", color="#d8e4e8")
    ax.set(title="Models with and without annotations by year",
           xlabel="Model year", ylabel="Models")
    ax.set_xticks(years)
    ax.set_xticklabels([str(year) for year in years])
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    add_date_basis_note(
        fig,
        "Counts include BMDB curated, CellML models with source files, and VCell models. "
        "They exclude JWS and BMDB uncurated/autogenerated records, which lack "
        "matching year-by-year annotation results. CellML models without a source "
        "file in the detailed audit are not counted as having no annotations.",
    )
    fig.savefig(OUTPUT / "annotation_counts_by_year.png", dpi=180)
    plt.close(fig)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    model_counts = load_annual_model_counts()
    annotation_years = load_annotation_years()
    year_series = [counts.keys() for counts in model_counts.values()]
    year_series.append({
        year
        for counts in annotation_years.values()
        for year, _ in counts
    })
    years = full_year_range(*year_series)

    plot_model_distribution(model_counts, years)
    plot_annotation_percentages(annotation_years, years)
    plot_annual_annotation_counts(annotation_years, years)
    print(f"Wrote three annual trend charts to {OUTPUT}")


if __name__ == "__main__":
    main()
