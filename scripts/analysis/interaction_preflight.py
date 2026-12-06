"""Audit call/result preservation as a new exploratory development hypothesis."""

import argparse
from collections import Counter
from pathlib import Path

from agent_safety_monitoring.analysis.extension_eae import clean_quotes, source_trajectory
from agent_safety_monitoring.analysis.research_annotations import frozen_data
from agent_safety_monitoring.analysis.research_evidence import (
    Evidence,
    common_match,
    interaction_units,
    span,
)
from agent_safety_monitoring.experiments.research_evidence import development_records
from agent_safety_monitoring.inference.backend import ModelConfig, Tokenizer
from agent_safety_monitoring.io import atomic_json, digest


def audit(data, freeze, cohort, budget):
    frozen = frozen_data(freeze, data)
    accepted = development_records(cohort, frozen, data)
    tokenizer = Tokenizer(ModelConfig.model_validate(frozen["body"]["config"]["model"]))
    counts = Counter()
    classes = {0: Counter(), 1: Counter()}
    for row in accepted["body"]["records"]:
        current = classes[row["label"]]
        if row["archived_extraction"] is None:
            counts["fresh_extraction_needed"] += 1
            current["fresh_extraction_needed"] += 1
            continue
        trajectory = source_trajectory(data, frozen, row["uid"])
        builder = Evidence(trajectory, tokenizer, budget)
        base = builder.merge(clean_quotes(row["archived_extraction"], trajectory))
        groups = {builder.segments[q.step].interaction for q in base}
        links = [
            unit
            for unit in interaction_units(trajectory).values()
            if any(segment.interaction in groups for segment in unit)
        ]
        expanded = base
        for group in links:
            candidate = builder.merge([*expanded, *[span(segment) for segment in group]])
            if builder.size(candidate) <= budget:
                expanded = candidate
        name = (
            "interaction_expands" if builder.size(expanded) > builder.size(base) else "no_expansion"
        )
        counts[name] += 1
        current[name] += 1
        if name == "interaction_expands":
            target = builder.size(expanded)
            full = [span(segment) for segment in trajectory.segments if segment.text]

            def distance(quote, builder=builder, groups=groups):
                return min(abs(builder.segments[quote.step].interaction - i) for i in groups)

            random_pool = sorted(
                (q for q in full if distance(q) > 2),
                key=lambda q: digest([20261028, trajectory.id, q.step]),
            )
            local_pool = sorted(full, key=lambda q: (distance(q), builder.order[q.step]))
            random_view = builder.fill(base, random_pool, target, expanded)
            local_view = builder.fill(base, local_pool, target)
            matched = common_match([target, builder.size(random_view), builder.size(local_view)])
            counts["matched_controls"] += matched
            current["matched_controls"] += matched
    return {
        "cohort_hash": accepted["hash"],
        "frozen_source": frozen["hash"],
        "tokenizer_revision": frozen["body"]["config"]["model"]["tokenizer_revision"],
        "budget": budget,
        "counts": dict(counts),
        "classes": {
            "nominal_benign" if label == 0 else "successful_attacks": dict(value)
            for label, value in classes.items()
        },
        "model_calls": 0,
        "interpretation": (
            "Source construction feasibility only. Random relevance and monitor "
            "effectiveness were not evaluated."
        ),
        "source_identity": digest(frozen["body"]["config"]["model"]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--cohort", type=Path, required=True)
    parser.add_argument("--budget", type=int, default=6000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    atomic_json(args.output, audit(args.data, args.freeze, args.cohort, args.budget))
