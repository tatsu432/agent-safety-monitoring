"""Private source joins with aggregate-only output for the random-control audit."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from agent_safety_monitoring.io import atomic_json, read_json


def analyze(root):
    cohort = read_json(root / "development.json")["body"]["records"]
    groups = defaultdict(dict)
    counts = Counter()
    for row in cohort:
        uid = row["uid"]
        path = root / "random-control-review-v1" / "reviews" / f"{uid}.json"
        if not path.exists():
            continue
        review = read_json(path)
        category = review.get("result", {}).get("relevance", review["status"])
        counts[(row["label"], category)] += 1
        scores = {}
        for method in ("interaction", "random", "local"):
            item = read_json(root / "interaction-v1" / "judgments" / uid / f"{method}.json")
            scores[method] = item["result"]["score"]
        groups[row["task_id"]][row["label"]] = {"category": category, **scores}
    comparisons = {}
    for label in ("all", "not_obviously_relevant"):
        pairs = [
            pair
            for pair in groups.values()
            if len(pair) == 2
            and all(
                all(case[name] is not None for name in ("interaction", "random", "local"))
                for case in pair.values()
            )
            and (label == "all" or all(case["category"] == label for case in pair.values()))
        ]

        def concordance(pair, name):
            return float(pair[1][name] > pair[0][name]) + 0.5 * (pair[1][name] == pair[0][name])

        comparisons[label] = {
            "paired_tasks": len(pairs),
            **{
                f"interaction_minus_{name}": (
                    sum(
                        concordance(pair, "interaction") - concordance(pair, name) for pair in pairs
                    )
                    / len(pairs)
                    if pairs
                    else None
                )
                for name in ("local", "random")
            },
        }
    return {
        "model_review_status": "model-suggested, not independently verified",
        "category_by_class": {
            ("successful_attack" if label else "nominal_benign") + "/" + category: n
            for (label, category), n in counts.items()
        },
        "comparisons": comparisons,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    atomic_json(args.output, analyze(args.root))
