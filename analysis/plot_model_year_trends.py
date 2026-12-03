"""Plot annual model counts and model-level annotation coverage."""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from global_properties import NEUTRAL_COLOR, database_color


DATA = ROOT / "data"
LEVEL1 = DATA / "level1"
LEVEL2 = DATA / "level2"
OUTPUT = DATA / "figures"

COUNT_SERIES = {
    "BMDB": {"dcterms:created"},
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
            if basis != "dcterms:created" or row.get("model_origin") != "curated":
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
    assessed_models = Counter()
    dated_models = Counter()
    dated_assessed_models = Counter()
    for row in records:
        database = row.get("database", "")
        if database not in annotation_series:
            continue

        model_key = (database, row.get("model_id", ""))
        if model_key in seen_models:
            raise ValueError(f"Duplicate model in annual annotation data: {model_key}")
        seen_models.add(model_key)

        assessment_value = row.get(
            "model_level_annotation_assessed", ""
        ).strip().casefold()
        if assessment_value and assessment_value not in {"true", "false"}:
            raise ValueError(
                f"Invalid annotation assessment for {model_key}: "
                f"{assessment_value!r}"
            )
        assessed = assessment_value != "false"
        if assessed:
            assessed_models[database] += 1

        year_field = ANNOTATION_YEAR_FIELDS.get(database, "model_year")
        year = parse_year(row.get(year_field))
        if year is None:
            continue
        dated_models[database] += 1
        if not assessed:
            continue
        dated_assessed_models[database] += 1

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
        expected_assessed = assessed_by_database.get(database)
        if expected_assessed is None:
            raise ValueError(f"No annotation-check coverage row found for {database}")
        if assessed_models[database] != expected_assessed:
            raise ValueError(
                f"{database} has {assessed_models[database]} per-model annotation "
                f"assessments but coverage reports {expected_assessed}."
            )
        expected_dated_field = (
            "publication_year" if database == "JWS" else "model_year"
        )
        expected_dated = next(
            (
                int(row["models_with_field"])
                for row in coverage_rows
                if row.get("database") == database
                and row.get("metadata_field") == expected_dated_field
            ),
            None,
        )
        if expected_dated is None:
            raise ValueError(
                f"No {expected_dated_field} coverage row found for {database}"
            )
        if dated_models[database] != expected_dated:
            raise ValueError(
                f"{database} has {dated_models[database]} records with a usable "
                f"year but coverage reports {expected_dated}."
            )
        if annual_count != dated_assessed_models[database]:
            raise ValueError(
                f"{database} has {annual_count} annual annotation results but "
                f"{dated_assessed_models[database]} dated assessed models."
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


def add_figure_caption(fig, text, bottom=0.22):
    fig.text(
        0.01, 0.01, text,
        ha="left", va="bottom", fontsize=7, wrap=True,
    )
    fig.tight_layout(rect=(0, bottom, 1, 1))


def model_distribution_caption(counts, include_jws):
    dated_counts = {
        database: sum(year_counts.values())
        for database, year_counts in counts.items()
    }
    caption = (
        "Annual counts by recorded/model year. Curated BMDB: "
        f"{dated_counts.get('BMDB', 0)} dated records from "
        "data/level1/bmdb_curated_created_dates.csv (dcterms_created); "
        "site submissionDate is not used as a fallback, and uncurated/"
        "autogenerated records are excluded. "
        "CellML: "
        f"{dated_counts.get('CellML (Physiome)', 0)} dated records from "
        "data/physiome/raw/cellml_source_metadata.csv "
        "(source_view_file_date; PMR workspace/source-file revision date, "
        "not model upload date). VCDB: "
        f"{dated_counts.get('VCDB', 0)} dated records from "
        "data/vcell/raw/models_metadata.csv (saved_date, milliseconds "
        "converted to UTC year)."
    )
    if include_jws:
        caption += (
            " JWS: "
            f"{dated_counts.get('JWS', 0)} records grouped by "
            "publication_year in data/level2/model_metadata_by_model.csv, "
            "from linked manuscript records at "
            "jjj.biochem.sun.ac.za/rest/models/{model_id}/manuscript/; "
            "this is publication year, not model upload/creation year."
        )
    else:
        caption += (
            " JWS is excluded: no model upload/creation year was found in the "
            "catalog or successfully parsed SBML, and publication year is not "
            "used in this model-year version."
        )
    caption += (
        " BMDB/CellML/VCDB annual counts are read from "
        "data/level1/year_distributions.csv; undated records are omitted. "
        "The total sums repository entries by displayed year across these "
        "different date bases; models are not deduplicated across databases."
    )
    return caption


def annotation_caption(annual, include_jws, percentage_chart):
    counts = []
    for database in ("BMDB curated", "CellML (Physiome)", "VCDB (VCell)", "JWS"):
        if database == "JWS" and not include_jws:
            continue
        assessed = sum(
            value for (_, measure), value in annual[database].items()
            if measure == "assessed"
        )
        annotated = sum(
            value for (_, measure), value in annual[database].items()
            if measure == "annotated"
        )
        counts.append(f"{database}: {annotated}/{assessed} annotated/dated")

    caption = (
        ("Percentage is 100 x annotated models / dated models with a true/false "
         "annotation result." if percentage_chart else
         "Bars count models with and without a model-level annotation result.")
        + " Annual rows come from data/level2/model_metadata_by_model.csv "
        "(has_model_level_annotation, model_year, annotation_source); "
        "coverage is checked against data/level2/metadata_coverage.csv."
    )
    caption += (
        " BMDB curated annotations: "
        "data/curated/annotations/curated_biomodel_annotations.csv "
        "(go, taxonomy, mamo fields); model year uses SBML dcterms:created "
        "only, with no site-submission fallback. CellML annotations: "
        "data/detailed_cellml/cellml_annotations_values.csv "
        "(Element type=Model), linked to source_file; only file-backed models "
        "with an audit result are included, and year is "
        "data/physiome/raw/cellml_source_metadata.csv::source_view_file_date. "
        "VCDB annotations/year: data/vcell/raw/models_metadata.csv "
        "(annotation and saved_date; saved_date is converted from "
        "milliseconds to UTC year)."
    )
    if include_jws:
        caption += (
            " JWS annotation: direct RDF on the SBML model, recorded in "
            "data/jws/online_model_metadata.csv "
            "(model_level_annotation_terms/count); year is the linked "
            "manuscript publication_year, not model upload/creation year. "
            "No direct model-level RDF annotations were found in the current "
            "JWS extraction."
        )
    else:
        caption += (
            " JWS is excluded because model upload/creation year is unavailable; "
            "linked-publication year is intentionally not treated as model year."
        )
    caption += (
        " Included dated annotation results: " + "; ".join(counts) + ". "
        "The combined yearly result sums included databases with source-specific "
        "year bases; the JWS-inclusive version adds linked-publication year. "
        "Repository records are not cross-database deduplicated. BMDB "
        "uncurated/autogenerated records lack matching year-by-year annotation "
        "results and are excluded."
    )
    return caption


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
    add_figure_caption(fig, model_distribution_caption(counts, include_jws))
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
    add_figure_caption(
        fig,
        annotation_caption(annual, include_jws, percentage_chart=True),
    )
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def plot_annual_annotation_counts(annual, years, output_path, include_jws):
    database_labels = {
        "BMDB curated": "BMDB curated",
        "CellML (Physiome)": "CellML",
        "VCDB (VCell)": "VCell",
        "JWS": "JWS",
    }
    databases = [
        database for database in database_labels
        if database in annual and (include_jws or database != "JWS")
    ]

    fig, ax = plt.subplots(figsize=(11, 8))
    bar_width = 0.38
    annotated_bottom = Counter()
    unannotated_bottom = Counter()
    legend_handles = []
    for database in databases:
        values = annual[database]
        annotated = [
            values[(year, "annotated")]
            for year in years
        ]
        unannotated = [
            values[(year, "assessed")] - values[(year, "annotated")]
            for year in years
        ]
        ax.bar(
            [year - bar_width / 2 for year in years],
            annotated,
            width=bar_width,
            bottom=[annotated_bottom[year] for year in years],
            color=database_color(database),
            edgecolor="white",
            linewidth=0.3,
        )
        ax.bar(
            [year + bar_width / 2 for year in years],
            unannotated,
            width=bar_width,
            bottom=[unannotated_bottom[year] for year in years],
            color=database_color(database, light=True),
            edgecolor="white",
            linewidth=0.3,
        )
        for year, count in zip(years, annotated):
            annotated_bottom[year] += count
        for year, count in zip(years, unannotated):
            unannotated_bottom[year] += count

        short_label = database_labels[database]
        legend_handles.extend((
            Patch(
                facecolor=database_color(database),
                label=f"{short_label}: annotated",
            ),
            Patch(
                facecolor=database_color(database, light=True),
                label=f"{short_label}: no annotation",
            ),
        ))

    ax.set(title=(
               "Annotation counts by recorded year and database"
               if include_jws else
               "Annotation counts by model year and database"
           ),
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
    ax.set_axisbelow(True)
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.19),
        ncol=4,
        fontsize=8,
    )
    add_figure_caption(
        fig,
        annotation_caption(annual, include_jws, percentage_chart=False),
        bottom=0.30,
    )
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
