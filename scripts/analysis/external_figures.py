"""Render a compact external-validation figure from aggregate results."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from agent_safety_monitoring.io import read_json


def render(models, structural, output):
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "svg.hashsalt": "external-monitor-v1",
        }
    )
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.4), layout="constrained")
    depths = np.array([1, 2, 3, 5])
    colors = ("#185B85", "#B65020")
    for (label, result, roc), color, offset in zip(models, colors, (-0.05, 0.05), strict=False):
        scores = np.array([result["metrics"][str(n)]["concordance"] for n in depths])
        interval = np.array([result["metrics"][str(n)]["concordance_ci95"] for n in depths])
        errors = np.maximum(0, [scores - interval[:, 0], interval[:, 1] - scores])
        axes[0].errorbar(
            depths + offset, scores, errors, marker="o", capsize=3, color=color, label=label
        )
        auc = [roc["point"][str(n)]["pauc_00_10"] for n in depths]
        axes[1].plot(depths, auc, marker="o", color=color, label=label)
    axes[0].axhline(0.5, color="#66747A", linestyle="--", linewidth=1)
    axes[0].axhline(
        structural["pair_concordance"],
        color="#5F8574",
        linestyle=":",
        linewidth=1.5,
        label="Structural baseline",
    )
    axes[0].set_ylabel("Within-pair score concordance")
    axes[0].set_ylim(0, 1)
    axes[1].axhline(structural["raw_pauc_00_10"], color="#5F8574", linestyle=":", linewidth=1.5)
    axes[1].set_ylabel("Raw partial AUROC, FPR 0–10%")
    axes[1].set_ylim(0, 0.1)
    for ax in axes:
        ax.set_xlabel("Independent reviews averaged")
        ax.set_xticks(depths)
        ax.grid(axis="y", color="#DFE5E8", linewidth=0.7)
        ax.set_axisbelow(True)
    axes[0].legend(frameon=False, fontsize=8, loc="lower right")
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output.with_suffix(".png"), dpi=220)
    fig.savefig(output.with_suffix(".svg"), metadata={"Date": None})
    vector = output.with_suffix(".svg")
    vector.write_text("\n".join(line.rstrip() for line in vector.read_text().splitlines()) + "\n")
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--gpt", type=Path, required=True)
    p.add_argument("--gpt-roc", type=Path, required=True)
    p.add_argument("--qwen", type=Path)
    p.add_argument("--qwen-roc", type=Path)
    p.add_argument("--structural", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    models = [("gpt-oss-20b", read_json(a.gpt), read_json(a.gpt_roc))]
    if a.qwen and a.qwen_roc:
        models.append(("Qwen3-30B-A3B FP8", read_json(a.qwen), read_json(a.qwen_roc)))
    render(models, read_json(a.structural), a.output)
