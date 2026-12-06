"""Descriptive low-FPR discrimination with common-valid whole-task uncertainty."""

import argparse
from pathlib import Path

import numpy as np
from external_models import load

from agent_safety_monitoring.analysis.operating_points import discrimination
from agent_safety_monitoring.io import atomic_json


def metrics(values):
    labels = values[:, :, 0].reshape(-1)
    output = {}
    for i, depth in enumerate((1, 2, 3, 5), 1):
        scores = values[:, :, i].reshape(-1)
        unique = sorted(set(scores), reverse=True)
        benign = [int(np.sum((labels == 0) & (scores == v))) for v in unique]
        attack = [int(np.sum((labels == 1) & (scores == v))) for v in unique]
        output[str(depth)] = discrimination(benign, attack)
    return output


def analyze(cohort, protocol, root, replicates=2000):
    identity, groups = load(cohort, protocol, root)
    tasks = sorted(
        t
        for t, pair in groups.items()
        if set(pair) == {0, 1} and all(None not in pair[label] for label in (0, 1))
    )
    if len(tasks) < 2:
        raise ValueError("At least two common-valid pairs required")
    values = np.array(
        [
            [[label, *[sum(groups[t][label][:n]) / n for n in (1, 2, 3, 5)]] for label in (0, 1)]
            for t in tasks
        ]
    )
    point = metrics(values)
    rng = np.random.default_rng(20261028)
    draws = {depth: [] for depth in point}
    for index in rng.integers(len(tasks), size=(replicates, len(tasks))):
        draw = metrics(values[index])
        for depth in draws:
            draws[depth].append(draw[depth]["pauc_00_10"])
    comparisons = {}
    for depth in ("1", "2", "3"):
        diff = np.array(draws["5"]) - np.array(draws[depth])
        comparisons[f"5_minus_{depth}"] = {
            "estimate": point["5"]["pauc_00_10"] - point[depth]["pauc_00_10"],
            "ci95": np.quantile(diff, [0.025, 0.975]).tolist(),
        }
    return {
        "protocol": identity["hash"],
        "eligible_pairs": len(groups),
        "common_valid_pairs": len(tasks),
        "point": point,
        "paired_partial_auc_differences": comparisons,
        "replicates": replicates,
        "scope": "Descriptive test-set ROC, no independently calibrated threshold.",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for field in ("cohort", "protocol", "root", "output"):
        p.add_argument("--" + field, type=Path, required=True)
    a = p.parse_args()
    atomic_json(a.output, analyze(a.cohort, a.protocol, a.root))
