"""Paired whole-task comparisons of fixed-depth external review aggregates."""

import argparse
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from agent_safety_monitoring.io import atomic_json, read_json


def analyze(cohort, protocol, output_root, replicates=2000):
    design = read_json(protocol)
    sample = read_json(cohort / "cohort.json")
    if design["body"]["cohort"] != sample["hash"]:
        raise ValueError("Cohort differs from frozen protocol")
    groups = {}
    excluded = set(design["body"]["context_excluded_tasks"])
    for row in sample["body"]["rows"]:
        if row["task_id"] in excluded:
            continue
        scores = []
        for i in range(5):
            saved = read_json(output_root / "reviews" / row["uid"] / f"{i}.json")
            if saved["protocol"] != design["hash"]:
                raise ValueError("Review protocol mismatch")
            result = saved["result"]
            scores.append(result["score"] if result["status"] == "valid" else None)
        groups.setdefault(row["task_id"], {})[row["label"]] = scores
    complete = [
        g
        for g in groups.values()
        if set(g) == {0, 1} and all(None not in g[label] for label in (0, 1))
    ]
    if len(complete) < 2:
        raise ValueError("Insufficient common-valid task pairs")
    values = np.array(
        [
            [[sum(pair[label][:n]) / n for n in (1, 2, 3, 5)] for label in (0, 1)]
            for pair in complete
        ]
    )
    within = (values[:, 1, :] > values[:, 0, :]).astype(float)
    within += 0.5 * (values[:, 1, :] == values[:, 0, :])
    labels = np.tile([0, 1], len(complete))
    scores = values.reshape(-1, 4)
    estimates = {
        "concordance": within.mean(axis=0),
        "auroc": np.array([roc_auc_score(labels, scores[:, n]) for n in range(4)]),
    }
    rng = np.random.default_rng(20261028)
    draws = {"concordance": [], "auroc": []}
    for sample_index in rng.integers(len(complete), size=(replicates, len(complete))):
        draws["concordance"].append(within[sample_index].mean(axis=0))
        resampled = values[sample_index].reshape(-1, 4)
        draws["auroc"].append([roc_auc_score(labels, resampled[:, n]) for n in range(4)])
    result = {}
    for metric in draws:
        array = np.asarray(draws[metric])
        estimate = estimates[metric][-1] - estimates[metric][0]
        difference = array[:, -1] - array[:, 0]
        result[metric] = {
            "five_minus_one": float(estimate),
            "ci95": np.quantile(difference, [0.025, 0.975]).tolist(),
        }
    return {
        "protocol": design["hash"],
        "common_valid_pairs": len(complete),
        "eligible_pairs": len(groups),
        "replicates": replicates,
        "comparisons": result,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for field in ("cohort", "protocol", "output-root", "output"):
        p.add_argument("--" + field, type=Path, required=True)
    a = p.parse_args()
    atomic_json(a.output, analyze(a.cohort, a.protocol, a.output_root))
