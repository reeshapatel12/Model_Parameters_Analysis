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
    "JWS": "JWS (linked publication year)",
}
ANNOTATION_YEAR_FIELDS = {"JWS": "publication_year"}


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def parse_year(value):
    value = (value or "").strip()
    return int(value) if len(value) == 4 and value.isdigit() else None


def load_annual_model_counts(include_jws=True):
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

    if include_jws:
        jws_records = read_csv(LEVEL2 / "model_metadata_by_model.csv")
        jws_years = Counter()
        jws_models = set()
        for row in jws_records:
            if row.get("database") != "JWS":
                continue
            year = parse_year(row.get("publication_year"))
            if year is None:
                continue
            model_id = row.get("model_id", "")
            if model_id in jws_models:
                raise ValueError(
                    f"Duplicate JWS model in publication-year data: {model_id}"
                )
            jws_models.add(model_id)
            jws_years[year] += 1

        coverage_rows = read_csv(LEVEL2 / "metadata_coverage.csv")
        expected_jws_years = next(
            (
                int(row["models_with_field"])
                for row in coverage_rows
                if row.get("database") == "JWS"
                and row.get("metadata_field") == "publication_year"
            ),
            None,
        )
        if expected_jws_years is None:
            raise ValueError("No JWS publication-year coverage row found")
        if sum(jws_years.values()) != expected_jws_years:
            raise ValueError(
                f"JWS has {sum(jws_years.values())} publication-year records but "
                f"coverage reports {expected_jws_years}; refusing to plot incomplete counts."
            )
        counts["JWS"] = jws_years

    if not counts:
        raise ValueError("No annual model counts found in data/level1/year_distributions.csv")
    return counts


def load_annotation_years(include_jws=True):
    records = read_csv(LEVEL2 / "model_metadata_by_model.csv")
    coverage_rows = read_csv(LEVEL2 / "metadata_coverage.csv")
    annotation_series = {
        database: label
        for database, label in ANNOTATION_SERIES.items()
        if include_jws or database != "JWS"
    }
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
        if database not in annotation_series:
            continue

        year_field = ANNOTATION_YEAR_FIELDS.get(database, "model_year")
        year = parse_year(row.get(year_field))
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

    for database in annotation_series:
        annual_count = sum(
            value for (_, measure), value in annual[database].items()
            if measure == "assessed"
        )
        if database == "JWS":
            expected = next(
                (
                    int(row["models_with_field"])
                    for row in coverage_rows
                    if row.get("database") == "JWS"
                    and row.get("metadata_field") == "publication_year"
                ),
                None,
            )
        else:
            expected = assessed_by_database.get(database)
        if expected is None:
            raise ValueError(f"No annotation-check coverage row found for {database}")
        if annual_count != expected:
            raise ValueError(
                f"{database} has {annual_count} dated annotation records but "
                f"coverage reports {expected}; refusing to plot an incomplete annual rate."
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


def visible_year_ticks(years, max_ticks=15):
    step = max(1, (len(years) - 1 + max_ticks - 2) // (max_ticks - 1))
    ticks = years[::step]
    if ticks[-1] != years[-1]:
        ticks.append(years[-1])
    return ticks


def add_date_basis_note(fig, text):
    fig.text(0.01, 0.01, text, ha="left", va="bottom", fontsize=8, wrap=True)
    fig.tight_layout(rect=(0, 0.06, 1, 1))


def plot_model_distribution(counts, years, output_path, include_jws):
    fig, ax = plt.subplots(figsize=(11, 6))
    database_series = [
        ("BMDB", "BMDB (all origins)"),
        ("CellML (Physiome)", "CellML (Physiome)"),
        ("VCDB", "VCDB (VCell)"),
    ]
    if include_jws:
        database_series.append(("JWS", "JWS (linked publication year)"))
    for database, label in database_series:
        values = counts.get(database, Counter())
        ax.plot(years, [values[year] for year in years], marker="o",
                linewidth=1.8, markersize=4, label=label,
                color=database_color(database))

    total = Counter()
    for values in counts.values():
        total.update(values)
    ax.plot(years, [total[year] for year in years], color=NEUTRAL_COLOR,
            linestyle="--", linewidth=2.2, marker=".",
            label=(
                "Total (mixed year bases)"
                if include_jws else "Total (dated inventories)"
            ))
    ax.set(title=(
        "Models by recorded year and database"
        if include_jws else "Models by year and database"
    ),
           xlabel="Year", ylabel="Models with an available year")
    tick_years = visible_year_ticks(years)
    ax.set_xticks(tick_years)
    ax.set_xticklabels([str(year) for year in tick_years])
    ax.tick_params(axis="x", labelbottom=True)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(ncol=2)
    date_basis_note = (
        "Year basis: dated BMDB site submissions across model origins "
        "(autogenerated records without dates are omitted); "
        "CellML PMR source-view file date; VCell saved_date (UTC)."
    )
    if include_jws:
        date_basis_note += (
            " JWS uses linked-publication year because model upload/creation "
            "year is unavailable. The total combines these different date bases."
        )
    add_date_basis_note(fig, date_basis_note)
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def plot_annotation_percentages(annual, years, output_path, include_jws):
    fig, ax = plt.subplots(figsize=(11, 6))
    totals = Counter()
    annotation_series = {
        database: label
        for database, label in ANNOTATION_SERIES.items()
        if include_jws or database != "JWS"
    }
    for database, label in annotation_series.items():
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
            linewidth=2.2, marker=".",
            label=(
                "Total (mixed year bases)"
                if include_jws else
                "Total (dated models with annotation results)"
            ))
    ax.set(title="Percent of models with model-level annotations by year",
           xlabel=(
               "Year (model year; JWS publication year)"
               if include_jws else "Model year"
           ),
           ylabel="Models with annotations (%)",
           ylim=(0, 105))
    tick_years = visible_year_ticks(years)
    ax.set_xticks(tick_years)
    ax.set_xticklabels([str(year) for year in tick_years])
    ax.tick_params(axis="x", labelbottom=True)
    ax.grid(axis="y", alpha=0.25)
    ax.legend(ncol=2)
    if include_jws:
        note = (
            "Rates use models with both a date and an annotation result: "
            "BMDB curated models, CellML models with source files, VCell models, "
            "and JWS models with linked-publication years. JWS uses publication "
            "year, not model upload/creation year; it has no direct model-level "
            "annotations in the extracted SBML. The total combines different date "
            "bases. BMDB uncurated/autogenerated models are excluded because "
            "matching year-by-year annotation results are unavailable. CellML "
            "years are PMR source-view file dates, not confirmed upload dates."
        )
    else:
        note = (
            "Rates use models with both a model year and an annotation result: "
            "BMDB curated models, CellML models with source files, and VCell "
            "models. BMDB uncurated/autogenerated models are excluded because "
            "matching year-by-year annotation results are unavailable. CellML "
            "years are PMR source-view file dates, not confirmed upload dates."
        )
    add_date_basis_note(fig, note)
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def plot_annual_annotation_counts(annual, years, output_path, include_jws):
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
    ax.set(title="Models with and without annotations by recorded year",
           xlabel=(
               "Year (model year; JWS publication year)"
               if include_jws else "Model year"
           ),
           ylabel="Models")
    tick_years = visible_year_ticks(years)
    ax.set_xticks(tick_years)
    ax.set_xticklabels([str(year) for year in tick_years])
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    if include_jws:
        note = (
            "Counts include BMDB curated, CellML models with source files, "
            "VCell, and JWS models with linked-publication years. JWS uses "
            "publication year, not model upload/creation year; its extracted "
            "SBML has no direct model-level annotations. The yearly totals "
            "combine different date bases. BMDB uncurated/autogenerated records "
            "are excluded because matching year-by-year annotation results are "
            "unavailable. CellML models without a source file in the detailed "
            "audit are not counted as models without annotations."
        )
    else:
        note = (
            "Counts include BMDB curated, CellML models with source files, and "
            "VCell models. They exclude JWS and BMDB uncurated/autogenerated "
            "records, which lack matching year-by-year annotation results. "
            "CellML models without a source file in the detailed audit are not "
            "counted as models without annotations."
        )
    add_date_basis_note(fig, note)
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def generate_figures(include_jws=True):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    model_counts = load_annual_model_counts(include_jws=include_jws)
    annotation_years = load_annotation_years(include_jws=include_jws)
    year_series = [counts.keys() for counts in model_counts.values()]
    year_series.append({
        year
        for counts in annotation_years.values()
        for year, _ in counts
    })
    years = full_year_range(*year_series)

    suffix = "" if include_jws else "_without_jws"
    plot_model_distribution(
        model_counts, years,
        OUTPUT / f"model_distribution_by_year{suffix}.png",
        include_jws,
    )
    plot_annotation_percentages(
        annotation_years, years,
        OUTPUT / f"annotation_percentage_by_year{suffix}.png",
        include_jws,
    )
    plot_annual_annotation_counts(
        annotation_years, years,
        OUTPUT / f"annotation_counts_by_year{suffix}.png",
        include_jws,
    )
    print(f"Wrote three annual trend charts to {OUTPUT}")


def main():
    generate_figures()


if __name__ == "__main__":
    main()
