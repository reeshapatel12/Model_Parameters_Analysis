#!/usr/bin/env python3
"""Generate Figures F6-F7: Species-count distribution with/without outliers."""

from __future__ import annotations

import csv
from collections import Counter
from math import ceil, log2
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from global_properties import database_color


def load_species_counts() -> tuple[list[dict], list[int]]:
    """Load and validate species counts from curated BioModels."""
    counts_path = ROOT / "data/detailed_curated/model_structure_counts.csv"
    with counts_path.open(newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))
    
    if not rows or "Total species" not in rows[0]:
        raise ValueError(f"Invalid species counts file: {counts_path}")
    
    # Get complete rows
    complete_rows = [row for row in rows if row.get("Download status") == "ok"]
    if not complete_rows:
        raise ValueError("No complete species counts found")
    
    # Extract species counts
    species_counts = [int(row["Total species"]) for row in complete_rows]
    
    return complete_rows, species_counts


def create_bin_edges(max_species: int) -> list[int]:
    """Create logarithmic bin edges with uniform width in log space."""
    # Use power-of-2 bins: [0,2), [2,4), [4,8), [8,16), ... 
    # This gives equal visual width when using symlog scale
    upper_power = max(1, ceil(log2(max_species + 1)))
    # Start with 0 and use 2^0, 2^1, 2^2, ... for consistent width
    bin_edges = [0] + [2 ** power for power in range(0, upper_power + 1)]
    return bin_edges


def create_figure_f6(complete_rows: list[dict], species_counts: list[int]) -> None:
    """Generate Figure F6: Species distribution with all models."""
    output = ROOT / "data/figures/level1_figure_f6_curated_biomodels_species_distribution.png"
    
    max_species = max(species_counts)
    bin_edges = create_bin_edges(max_species)
    
    # Find largest models
    largest_rows = sorted(
        complete_rows,
        key=lambda row: (-int(row["Total species"]), row["Model"]),
    )[:5]
    largest_model = largest_rows[0]
    
    # Count outliers
    outlier_threshold = 1000
    large_model_count = sum(count >= outlier_threshold for count in species_counts)
    
    # Count excluded statuses
    status_counts = Counter(row.get("Download status", "") for row in 
                           csv.DictReader((ROOT / "data/detailed_curated/model_structure_counts.csv").open(newline="", encoding="utf-8-sig")))
    excluded_statuses = ", ".join(
        f"{status} {count}"
        for status, count in sorted(status_counts.items())
        if status != "ok"
    ) or "none"
    
    # Build caption
    cutoffs_text = ", ".join(f"{edge:,}" for edge in bin_edges)
    caption = (
        "Species-count distribution for curated BioModels models. "
        f"Data from /data/detailed_curated/model_structure_counts.csv. "
        f"Complete species counts: {len(complete_rows)}/{len(complete_rows) + (len(status_counts) - 1)} models; "
        f"other extraction statuses excluded: {excluded_statuses}. "
        f"Bin edges (uniform width in log space): {cutoffs_text}. "
        f"X-axis uses symlog scale. The largest model has {max_species:,} species ({largest_model['Model']}); "
        f"{large_model_count} models have ≥{outlier_threshold:,} species."
    )
    
    # Create figure
    fig, ax = plt.subplots(figsize=(12, 7))
    
    ax.hist(
        species_counts,
        bins=bin_edges,
        color=database_color("BMDB curated"),
        edgecolor="white",
        linewidth=0.5,
    )
    
    ax.set_xscale("symlog", linthresh=1)
    
    # Set ticks
    x_ticks = [0, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192]
    x_ticks = [tick for tick in x_ticks if tick <= bin_edges[-1]]
    ax.set_xticks(x_ticks)
    ax.set_xticklabels([str(tick) for tick in x_ticks], rotation=45)
    
    ax.set_xlim(0, bin_edges[-1])
    ax.set_xlabel("Total species per model (symlog scale)", fontsize=12)
    ax.set_ylabel("Number of models", fontsize=12)
    ax.set_title("Species Distribution - All Models (with outliers)", fontsize=14, fontweight="bold")
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)
    
    # Add statistics box
    ax.text(
        0.98, 0.96,
        f"Models with ≥{outlier_threshold:,} species: {large_model_count}\nTotal models: {len(species_counts)}",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=9,
        bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.8},
    )
    
    # Add caption
    fig.text(0.5, -0.05, caption, ha="center", fontsize=9, wrap=True)
    
    # Save
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=180, bbox_inches="tight")
    plt.close()
    
    print(f"✓ Saved Figure F6 to {output}")
    zero_count = sum(1 for c in species_counts if c == 0)
    print(f"  {len(species_counts)} models analyzed")
    print(f"  {zero_count} models with 0 species")
    print(f"  {large_model_count} models with ≥{outlier_threshold:,} species")
    print(f"  Max species: {max_species:,} ({largest_model['Model']})")


def create_figure_f7(complete_rows: list[dict], species_counts: list[int]) -> None:
    """Generate Figure F7: Species distribution without outliers."""
    output = ROOT / "data/figures/level1_figure_f7_curated_biomodels_species_distribution_without_outliers.png"
    
    max_species = max(species_counts)
    bin_edges = create_bin_edges(max_species)
    
    # Apply outlier filter
    outlier_threshold = 1000
    outlier_rows = [row for row in complete_rows if int(row["Total species"]) >= outlier_threshold]
    outlier_ids = {row["Model"] for row in outlier_rows}
    outlier_count = len(outlier_ids)
    
    filtered_rows = [row for row in complete_rows if row["Model"] not in outlier_ids]
    filtered_counts = [int(row["Total species"]) for row in filtered_rows]
    
    if not filtered_counts:
        raise ValueError("No models remain after filtering outliers")
    
    # Find largest remaining model
    filtered_max = max(filtered_counts)
    largest_remaining = next(
        row for row in filtered_rows
        if int(row["Total species"]) == filtered_max
    )
    
    # Build caption
    cutoffs_text = ", ".join(f"{edge:,}" for edge in bin_edges)
    caption = (
        "Species-count distribution for curated BioModels models (outliers removed). "
        f"Data from /data/detailed_curated/model_structure_counts.csv. "
        f"Excluded {outlier_count} models with ≥{outlier_threshold:,} species; {len(filtered_rows)} models remain. "
        f"Bin edges (uniform width in log space): {cutoffs_text}. "
        f"X-axis uses symlog scale. Largest remaining model: {filtered_max:,} species ({largest_remaining['Model']})."
    )
    
    # Create figure
    fig, ax = plt.subplots(figsize=(12, 7))
    
    ax.hist(
        filtered_counts,
        bins=bin_edges,
        color=database_color("BMDB curated"),
        edgecolor="white",
        linewidth=0.5,
    )
    
    ax.set_xscale("symlog", linthresh=1)
    
    # Set ticks
    x_ticks = [0, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192]
    x_ticks = [tick for tick in x_ticks if tick <= bin_edges[-1]]
    ax.set_xticks(x_ticks)
    ax.set_xticklabels([str(tick) for tick in x_ticks], rotation=45)
    
    ax.set_xlim(0, bin_edges[-1])
    ax.set_xlabel("Total species per model (symlog scale)", fontsize=12)
    ax.set_ylabel("Number of models", fontsize=12)
    ax.set_title("Species Distribution - Outliers Removed (Species < 1000)", fontsize=14, fontweight="bold")
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)
    
    # Add statistics box
    ax.text(
        0.98, 0.96,
        f"Outliers excluded: {outlier_count}\nRemaining models: {len(filtered_rows)}",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=9,
        bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.8},
    )
    
    # Add caption
    fig.text(0.5, -0.05, caption, ha="center", fontsize=9, wrap=True)
    
    # Save
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=180, bbox_inches="tight")
    plt.close()
    
    print(f"✓ Saved Figure F7 to {output}")
    zero_count = sum(1 for c in filtered_counts if c == 0)
    print(f"  {len(filtered_rows)} models analyzed")
    print(f"  {zero_count} models with 0 species")
    print(f"  Max species: {filtered_max:,} ({largest_remaining['Model']})")


if __name__ == "__main__":
    complete_rows, species_counts = load_species_counts()
    
    print("Generating figures F6 and F7...")
    print()
    
    create_figure_f6(complete_rows, species_counts)
    print()
    create_figure_f7(complete_rows, species_counts)
    
    print()
    print("✓ All figures generated successfully!")
