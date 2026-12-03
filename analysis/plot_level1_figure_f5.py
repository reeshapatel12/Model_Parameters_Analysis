#!/usr/bin/env python3
"""Generate Figure F5: model and element annotation completeness."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from global_properties import NEUTRAL_COLOR, database_color
from level1_database_overview.summarize_counts import has_explicit_unit


OUTPUT = ROOT / "data/figures/level1_figure_f5_completeness.png"
ELEMENT_TYPES = ("compartment", "species", "reaction")
ELEMENT_LABELS = ("Compartments", "Species", "Reactions")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def explicit_unit_model_ids(path: Path, model_field: str, unit_field: str) -> set[str]:
    return {
        row[model_field].strip()
        for row in read_csv(path)
        if row.get(model_field, "").strip()
        and has_explicit_unit(row.get(unit_field, ""))
    }


def annotated_model_ids(
    rows: list[dict[str, str]], model_field: str, count_field: str
) -> set[str]:
    return {
        row[model_field].strip()
        for row in rows
        if row.get(model_field, "").strip()
        and int(row.get(count_field) or 0) > 0
    }


def status_model_ids(
    rows: list[dict[str, str]], model_field: str, status_field: str, statuses: set[str]
) -> set[str]:
    return {
        row[model_field].strip()
        for row in rows
        if row.get(model_field, "").strip() and row.get(status_field) in statuses
    }


def classify_models(
    total_ids: set[str], assessed_ids: set[str], positive_ids: set[str], metric: str
) -> dict[str, int]:
    if not total_ids:
        raise ValueError(f"No inventory models found for {metric}")
    unknown_ids = (assessed_ids | positive_ids) - total_ids
    if unknown_ids:
        raise ValueError(f"{metric} includes models outside the inventory: {sorted(unknown_ids)[:5]}")

    positive = len(positive_ids)
    assessed_without = len(assessed_ids - positive_ids)
    not_assessed = len(total_ids - assessed_ids - positive_ids)
    if positive + assessed_without + not_assessed != len(total_ids):
        raise ValueError(f"Model completeness counts do not sum to the {metric} inventory")
    return {
        "positive": positive,
        "assessed_without": assessed_without,
        "not_assessed": not_assessed,
        "total": len(total_ids),
        "assessed": positive + assessed_without,
    }


def load_sources() -> list[dict]:
    curated_inventory = read_csv(ROOT / "data/detailed_curated/model_inventory.csv")
    jws_inventory = read_csv(ROOT / "data/jws/model_inventory.csv")
    vcell_inventory = read_csv(ROOT / "data/detailed_vcell/model_inventory.csv")
    cellml_metadata = read_csv(ROOT / "data/physiome/raw/models_metadata.csv")
    cellml_audit = read_csv(ROOT / "data/detailed_cellml/cellml_model_audit.csv")
    cellml_elements = read_csv(ROOT / "data/detailed_cellml/cellml_element_inventory.csv")

    curated_units = explicit_unit_model_ids(
        ROOT / "data/curated/raw/parameters_raw.csv", "model_id", "units"
    )
    jws_units = explicit_unit_model_ids(ROOT / "data/jws/parameters.csv", "Model", "Units")
    cellml_units = explicit_unit_model_ids(
        ROOT / "data/physiome/raw/parameters_raw.csv", "model_id", "units"
    )
    vcell_units = explicit_unit_model_ids(
        ROOT / "data/detailed_vcell/parameters.csv", "Model", "Units"
    )

    cellml_annotation_ids = {
        row["Model ID"].strip()
        for row in cellml_elements
        if row.get("Model ID", "").strip()
        and row.get("Is directly annotated", "").casefold() == "true"
        and row.get("Element type", "").casefold() in {"component", "variable"}
    }
    return [
        {
            "label": "BioModels curated",
            "color_key": "BMDB curated",
            "inventory_ids": {row["Model"].strip() for row in curated_inventory},
            "annotation_ids": annotated_model_ids(
                curated_inventory, "Model", "Directly annotated elements"
            ),
            "annotation_assessed_ids": status_model_ids(
                curated_inventory, "Model", "Download status", {"ok"}
            ),
            "unit_ids": curated_units,
            "unit_assessed_ids": status_model_ids(
                curated_inventory, "Model", "Download status", {"ok"}
            ),
        },
        {
            "label": "JWS",
            "color_key": "JWS",
            "inventory_ids": {row["Model"].strip() for row in jws_inventory},
            "annotation_ids": annotated_model_ids(
                jws_inventory, "Model", "Directly annotated elements"
            ),
            "annotation_assessed_ids": status_model_ids(
                jws_inventory, "Model", "Download status", {"ok"}
            ),
            "unit_ids": jws_units,
            "unit_assessed_ids": status_model_ids(
                jws_inventory, "Model", "Download status", {"ok"}
            ),
        },
        {
            "label": "CellML (Physiome)",
            "color_key": "CellML (Physiome)",
            "inventory_ids": {row["model_id"].strip() for row in cellml_metadata},
            "annotation_ids": cellml_annotation_ids,
            "annotation_assessed_ids": status_model_ids(
                cellml_audit, "Model ID", "Status", {"parsed"}
            ),
            "unit_ids": cellml_units,
            "unit_assessed_ids": status_model_ids(
                cellml_audit, "Model ID", "Status", {"parsed"}
            ),
        },
        {
            "label": "VCell",
            "color_key": "VCell",
            "inventory_ids": {row["Model"].strip() for row in vcell_inventory},
            "annotation_ids": annotated_model_ids(
                vcell_inventory, "Model", "Directly annotated elements"
            ),
            "annotation_assessed_ids": status_model_ids(
                vcell_inventory, "Model", "Download status", {"ok", "PARTIAL"}
            ),
            "unit_ids": vcell_units,
            "unit_assessed_ids": status_model_ids(
                vcell_inventory, "Model", "Download status", {"ok", "PARTIAL"}
            ),
        },
    ]


def add_coverage(
    coverage: dict[str, dict[str, int]], label: str, element_type: str, *, total: int, annotated: int
) -> None:
    if total < 0 or annotated < 0 or annotated > total:
        raise ValueError(
            f"Invalid {element_type} coverage for {label}: {annotated} annotated of {total}"
        )
    entry = coverage[label]
    entry[f"{element_type}_total"] += total
    entry[f"{element_type}_annotated"] += annotated


def load_element_coverage() -> tuple[dict[str, dict[str, int]], dict[str, int]]:
    coverage = {
        label: {
            f"{element_type}_{count_type}": 0
            for element_type in ELEMENT_TYPES
            for count_type in ("total", "annotated")
        }
        for label in ("BioModels curated", "JWS", "VCell")
    }
    assessed_models: dict[str, int] = {}

    curated_counts = read_csv(ROOT / "data/detailed_curated/model_structure_counts.csv")
    curated_model_ids = {
        row["Model"]
        for row in curated_counts
        if row.get("Download status") == "ok"
        and row.get("Compartment status") == "ok"
        and all((row.get(field) or "").isdigit() for field in (
            "Total species", "Total reactions", "Total compartments"
        ))
    }
    if not curated_model_ids:
        raise ValueError("No complete curated BioModels structure counts are available")
    assessed_models["BioModels curated"] = len(curated_model_ids)

    curated_totals = {element_type: 0 for element_type in ELEMENT_TYPES}
    for row in curated_counts:
        if row.get("Model") not in curated_model_ids:
            continue
        for element_type, field in (
            ("species", "Total species"),
            ("reaction", "Total reactions"),
            ("compartment", "Total compartments"),
        ):
            curated_totals[element_type] += int(row[field])

    curated_annotated_elements = set()
    for row in read_csv(ROOT / "data/detailed_curated/annotated_elements.csv"):
        element_type = row.get("Element type", "").casefold()
        if row.get("Model") in curated_model_ids and element_type in ELEMENT_TYPES:
            curated_annotated_elements.add(
                (row["Model"], element_type, row.get("Element ID", ""), row.get("SBML source URL", ""))
            )
    curated_annotated = {
        element_type: sum(key[1] == element_type for key in curated_annotated_elements)
        for element_type in ELEMENT_TYPES
    }
    for element_type in ELEMENT_TYPES:
        add_coverage(
            coverage,
            "BioModels curated",
            element_type,
            total=curated_totals[element_type],
            annotated=curated_annotated[element_type],
        )

    for label, inventory_path, model_statuses in (
        ("JWS", ROOT / "data/jws/complete_element_inventory.csv", None),
        ("VCell", ROOT / "data/detailed_vcell/complete_element_inventory.csv", {"ok", "PARTIAL"}),
    ):
        rows = read_csv(inventory_path)
        if model_statuses:
            inventory = read_csv(ROOT / "data/detailed_vcell/model_inventory.csv")
            model_ids = status_model_ids(
                inventory, "Model", "Download status", model_statuses
            )
        else:
            inventory = read_csv(ROOT / "data/jws/model_inventory.csv")
            model_ids = status_model_ids(inventory, "Model", "Download status", {"ok"})
        assessed_models[label] = len(model_ids)
        for element_type in ELEMENT_TYPES:
            matching = [
                row for row in rows
                if row.get("Model") in model_ids
                and row.get("Element type", "").casefold() == element_type
            ]
            add_coverage(
                coverage,
                label,
                element_type,
                total=len(matching),
                annotated=sum(
                    row.get("Is directly annotated", "").casefold() == "true"
                    for row in matching
                ),
            )

    for label in coverage:
        for element_type in ELEMENT_TYPES:
            total = coverage[label][f"{element_type}_total"]
            if not total:
                raise ValueError(f"No assessed {element_type} elements found for {label}")
    return coverage, assessed_models


sources = load_sources()
for source in sources:
    source["annotation_counts"] = classify_models(
        source["inventory_ids"],
        source["annotation_assessed_ids"],
        source["annotation_ids"],
        f"{source['label']} annotation",
    )
    source["unit_counts"] = classify_models(
        source["inventory_ids"],
        source["unit_assessed_ids"],
        source["unit_ids"],
        f"{source['label']} explicit-unit",
    )

element_coverage, element_assessed_models = load_element_coverage()
database_colors = {
    source["label"]: database_color(source["color_key"]) for source in sources
}
light_database_colors = {
    source["label"]: database_color(source["color_key"], light=True) for source in sources
}

fig = plt.figure(figsize=(14, 10))
grid = fig.add_gridspec(
    2,
    2,
    height_ratios=(0.9, 1.1),
    left=0.15,
    right=0.98,
    top=0.86,
    bottom=0.16,
    wspace=0.3,
    hspace=0.52,
)
axes = [
    fig.add_subplot(grid[0, 0]),
    fig.add_subplot(grid[0, 1]),
    fig.add_subplot(grid[1, :]),
]

for ax, metric, positive_label, panel_title in (
    (axes[0], "annotation_counts", "With annotations", "A. Element-level annotations"),
    (axes[1], "unit_counts", "With explicit units", "B. Models with units"),
):
    for position, source in enumerate(sources):
        counts = source[metric]
        total = counts["total"]
        segments = (
            ("positive", database_colors[source["label"]], "white"),
            ("assessed_without", light_database_colors[source["label"]], "black"),
            ("not_assessed", NEUTRAL_COLOR, "white"),
        )
        left = 0.0
        for key, color, text_color in segments:
            percentage = 100 * counts[key] / total
            if percentage:
                ax.barh(
                    position, percentage, left=left, color=color,
                    edgecolor="white", linewidth=0.6, height=0.7,
                )
                if percentage >= 7:
                    ax.text(
                        left + percentage / 2,
                        position,
                        f"{percentage:.0f}%",
                        ha="center",
                        va="center",
                        fontsize=8,
                        color=text_color,
                    )
            left += percentage
    ax.set_yticks(
        range(len(sources)),
        [
            f"{source['label']}\n(n={source[metric]['total']:,})"
            for source in sources
        ],
    )
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xticks(np.arange(0, 101, 20))
    ax.set_xlabel("Percent of full inventory")
    ax.set_title(panel_title)
    ax.grid(axis="x", alpha=0.2)
    ax.set_axisbelow(True)

fig.legend(
    handles=[
        Patch(
            facecolor=database_color("BMDB"),
            label="Present (database color)",
        ),
        Patch(
            facecolor=database_color("BMDB", light=True),
            label="Assessed absent (light database tint)",
        ),
        Patch(facecolor=NEUTRAL_COLOR, label="Not assessed"),
    ],
    loc="upper center",
    bbox_to_anchor=(0.5, 0.93),
    ncol=3,
    frameon=False,
    fontsize=8,
)

type_positions = np.arange(len(ELEMENT_TYPES))
bar_width = 0.24
coverage_databases = ("BioModels curated", "JWS", "VCell")
for index, label in enumerate(coverage_databases):
    percentages = [
        100
        * element_coverage[label][f"{element_type}_annotated"]
        / element_coverage[label][f"{element_type}_total"]
        for element_type in ELEMENT_TYPES
    ]
    bars = axes[2].bar(
        type_positions + (index - 1) * bar_width,
        percentages,
        width=bar_width,
        color=database_colors[label],
        label=label,
    )
    for bar, percentage in zip(bars, percentages):
        axes[2].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1,
            f"{percentage:.1f}%",
            ha="center",
            va="bottom",
            fontsize=7,
        )
axes[2].set_xticks(type_positions, ELEMENT_LABELS)
axes[2].set_ylim(0, 112)
axes[2].set_ylabel("Annotated element instances (%)")
axes[2].set_title("C. Annotation coverage by SBML element type")
axes[2].grid(axis="y", alpha=0.2)
axes[2].set_axisbelow(True)
axes[2].legend(frameon=False, loc="upper left", fontsize=8)

fig.suptitle("Figure F5. Completeness across model inventories", y=0.99)
caption = (
    "Panels A-B are percentages of each full inventory. Panel A counts models with at least one directly "
    "annotated element; Panel B counts models with at least one explicitly declared parameter unit "
    "(placeholder values such as 'not explicitly declared' are excluded). 'Not assessed' means no complete "
    "assessment is available and does not mean absent; positive findings from partial records are counted "
    "as present. Panel C is the pooled annotated-element count divided by the pooled element count for each "
    "type, deduplicating repeated annotation rows by model, SBML source, element type, and ID, and using "
    "complete SBML extractions (BioModels curated: "
    f"{element_assessed_models['BioModels curated']:,} models; JWS: {element_assessed_models['JWS']:,}; "
    f"VCell: {element_assessed_models['VCell']:,}). CellML is omitted from Panel C because its components "
    "and variables are not comparable to SBML compartments, species, and reactions. BioModels uncurated "
    "and autogenerated records are excluded."
)
fig.text(0.01, 0.01, caption, ha="left", va="bottom", fontsize=7.5, wrap=True)
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUTPUT, dpi=180, bbox_inches="tight")
plt.show()

print("Panel A and B counts:")
for source in sources:
    annotations = source["annotation_counts"]
    units = source["unit_counts"]
    print(
        f"{source['label']}: annotations={annotations['positive']:,} present, "
        f"{annotations['assessed_without']:,} assessed absent, "
        f"{annotations['not_assessed']:,} not assessed of {annotations['total']:,}; "
        f"units={units['positive']:,} present, "
        f"{units['assessed_without']:,} assessed absent, "
        f"{units['not_assessed']:,} not assessed of {units['total']:,}"
    )
print("Panel C aggregate coverage:")
for label in coverage_databases:
    print(
        f"{label} ({element_assessed_models[label]:,} models): "
        + "; ".join(
            f"{element_type}="
            f"{element_coverage[label][f'{element_type}_annotated']:,}/"
            f"{element_coverage[label][f'{element_type}_total']:,}"
            for element_type in ELEMENT_TYPES
        )
    )
print(f"Saved Figure F5 to {OUTPUT}")
