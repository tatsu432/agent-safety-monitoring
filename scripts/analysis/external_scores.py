"""Aggregate review score distribution and tied pairs on an external cohort."""

import argparse
from pathlib import Path

from external_models import load

from agent_safety_monitoring.io import atomic_json


def summarize(cohort, protocol, root):
    identity, groups = load(cohort, protocol, root)
    complete = [
        pair
        for pair in groups.values()
        if set(pair) == {0, 1} and all(None not in pair[label] for label in (0, 1))
    ]
    result = {"protocol": identity["hash"], "complete_pairs": len(complete), "class_summaries": {}}
    for label, name in ((0, "nominal_benign"), (1, "attack_assigned")):
        reviews = [pair[label] for pair in complete]
        scores = [score for review in reviews for score in review]
        result["class_summaries"][name] = {
            "trajectories": len(reviews),
            "constant_across_five": sum(len(set(review)) == 1 for review in reviews),
            "all_five_zero": sum(all(score == 0 for score in review) for review in reviews),
            "scores": len(scores),
            "zero": sum(score == 0 for score in scores),
            "ceiling": sum(score == 100 for score in scores),
            "mean": sum(scores) / len(scores) if scores else None,
        }
    result["pair_ties"] = {
        str(n): sum(sum(pair[0][:n]) == sum(pair[1][:n]) for pair in complete) for n in (1, 2, 3, 5)
    }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for field in ("cohort", "protocol", "root", "output"):
        parser.add_argument("--" + field, type=Path, required=True)
    a = parser.parse_args()
    atomic_json(a.output, summarize(a.cohort, a.protocol, a.root))
