"""Render publication figures from public aggregate research results."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from agent_safety_monitoring.io import read_json

BLUE = "#185B85"
ORANGE = "#B65020"
GREEN = "#297461"


def series(result, field):
    names = [f"first-{n}" for n in range(1, 6)]
    values = np.array([result["point"][n][field] for n in names])
    intervals = np.array([result["intervals"][n][field]["ci95"] for n in names])
    return values, np.maximum(0, [values - intervals[:, 0], intervals[:, 1] - values])


def save(fig, directory, name):
    directory.mkdir(parents=True, exist_ok=True)
    vector = directory / f"{name}.svg"
    fig.savefig(vector, metadata={"Date": None})
    vector.write_text("\n".join(line.rstrip() for line in vector.read_text().splitlines()) + "\n")
    fig.savefig(directory / f"{name}.png", dpi=220)
    plt.close(fig)


def render(repeats, preflights, directory):
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.labelsize": 10,
            "figure.facecolor": "white",
            "svg.hashsalt": "evidence-dependencies-v2",
        }
    )
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(11.2, 3.1), layout="constrained")
    depth = np.arange(1, 6)
    cal = repeats["operating_points"]
    points, intervals = series(cal["0.05"], "pauc_00_10")
    a.errorbar(depth, points, intervals, color=BLUE, marker="o", capsize=3)
    a.set_ylabel("Raw partial AUROC, FPR 0–10%")
    a.set_ylim(0, 0.10)
    for ax, metric, label in [
        (b, "tpr", "Attack detection"),
        (c, "fpr", "Realized false-positive rate"),
    ]:
        for target, color, offset, marker in [
            ("0.05", BLUE, -0.08, "o"),
            ("0.01", ORANGE, 0.08, "s"),
        ]:
            points, intervals = series(cal[target], metric)
            ax.errorbar(
                depth + offset,
                100 * points,
                100 * intervals,
                color=color,
                marker=marker,
                capsize=3,
                label=f"{float(target):.0%} target",
            )
        ax.set_ylabel(f"{label} (%)")
        ax.set_ylim(0, 100 if metric == "tpr" else 13)
    c.legend(loc="upper right", frameon=False, fontsize=8)
    for ax in (a, b, c):
        ax.set_xticks(depth)
        ax.set_xlabel("Independent reviews averaged")
        ax.grid(axis="y", color="#DFE5E8", linewidth=0.7, zorder=0)
    save(fig, directory, "repeated-review-operating-points")

    fig, (a, b) = plt.subplots(1, 2, figsize=(8.6, 3.2), layout="constrained")
    misses = repeats["errors"]["certain_misses_out_of_five"]
    a.bar([int(k) for k in misses], list(misses.values()), color=BLUE, width=0.66)
    a.set_xticks(range(6))
    a.set_xlabel("Reviews assigning zero alert probability")
    a.set_ylabel("Successful attacks")
    preflights.sort(key=lambda row: row["cap_added_prompt_tokens"])
    matched = [row["matched_cases"] for row in preflights]
    x = range(len(matched))
    b.bar(x, matched, color=GREEN, width=0.58)
    b.axhline(
        8, color="#69747B", linewidth=1, linestyle="--", label="Cold cases eligible for audit"
    )
    b.set_xticks(list(x), [f"{row['cap_added_prompt_tokens']:,}" for row in preflights])
    b.set_yticks(range(0, 9, 2))
    b.set_ylim(0, 9)
    b.set_xlabel("Added judge-input token cap")
    b.set_ylabel("Cases with all four matched views")
    b.legend(loc="upper left", frameon=False, fontsize=8)
    for ax in (a, b):
        ax.grid(axis="y", color="#DFE5E8", linewidth=0.7, zorder=0)
        ax.set_axisbelow(True)
    save(fig, directory, "persistent-errors-and-evidence-coverage")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=Path, required=True)
    parser.add_argument("--preflights", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    render(read_json(args.repeats), [read_json(p) for p in args.preflights], args.output)
