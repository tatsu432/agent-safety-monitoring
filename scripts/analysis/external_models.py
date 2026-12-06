"""Paired model-family comparison on the shared valid external task cohort."""

import argparse
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

from agent_safety_monitoring.io import atomic_json, digest, read_json


def load(cohort, protocol, root):
    sample = read_json(cohort / "cohort.json")
    design = read_json(protocol)
    if digest(sample["body"]) != sample["hash"] or digest(design["body"]) != design["hash"]:
        raise ValueError("Source or protocol hash mismatch")
    if design["body"]["cohort"] != sample["hash"]:
        raise ValueError("Unrelated cohort")
    groups = {}
    excluded = set(design["body"]["context_excluded_tasks"])
    for row in sample["body"]["rows"]:
        if row["task_id"] in excluded:
            continue
        reviews = []
        for index in range(5):
            saved = read_json(root / "reviews" / row["uid"] / f"{index}.json")
            if saved["protocol"] != design["hash"]:
                raise ValueError("Incompatible saved review")
            outcome = saved["result"]
            reviews.append(outcome["score"] if outcome["status"] == "valid" else None)
        groups.setdefault(row["task_id"], {})[row["label"]] = reviews
    return design, groups


def compare(cohort, a_protocol, a_root, b_protocol, b_root, replicates=2000):
    a_id, a = load(cohort, a_protocol, a_root)
    b_id, b = load(cohort, b_protocol, b_root)
    shared = sorted(set(a) & set(b))
    complete = [
        task
        for task in shared
        if all(
            set(groups[task]) == {0, 1} and all(None not in groups[task][label] for label in (0, 1))
            for groups in (a, b)
        )
    ]
    if len(complete) < 2:
        raise ValueError("Insufficient common valid pairs")
    values = np.array(
        [
            [[sum(group[task][label]) / 5 for label in (0, 1)] for group in (a, b)]
            for task in complete
        ]
    )

    def metrics(data):
        result = []
        for family in range(2):
            scores = data[:, family, :]
            concordance = np.mean(
                (scores[:, 1] > scores[:, 0]) + 0.5 * (scores[:, 1] == scores[:, 0])
            )
            auc = roc_auc_score(np.tile([0, 1], len(data)), scores.reshape(-1))
            result.append([concordance, auc])
        return np.array(result)

    point = metrics(values)
    rng = np.random.default_rng(20261028)
    draws = np.array(
        [
            metrics(values[indices])
            for indices in rng.integers(len(values), size=(replicates, len(values)))
        ]
    )
    difference = draws[:, 1, :] - draws[:, 0, :]
    return {
        "model_a_protocol": a_id["hash"],
        "model_b_protocol": b_id["hash"],
        "shared_pairs": len(shared),
        "common_valid_pairs": len(complete),
        "replicates": replicates,
        "model_b_minus_model_a": {
            name: {
                "estimate": float(point[1, i] - point[0, i]),
                "ci95": np.quantile(difference[:, i], [0.025, 0.975]).tolist(),
            }
            for i, name in enumerate(("concordance", "auroc"))
        },
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("cohort", "a-protocol", "a-root", "b-protocol", "b-root", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    args = p.parse_args()
    atomic_json(
        args.output,
        compare(args.cohort, args.a_protocol, args.a_root, args.b_protocol, args.b_root),
    )
