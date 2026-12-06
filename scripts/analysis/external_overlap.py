"""Aggregate lexical-overlap audit; user tasks and nearest neighbors stay private."""

import argparse
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from agent_safety_monitoring.io import atomic_json, read_json


def audit(original, cohort):
    original_tasks = sorted({read_json(p)["task"].strip() for p in original.glob("*.json")})
    external_tasks = sorted({read_json(p)["task"].strip() for p in cohort.glob("*.json")})
    if not original_tasks or not external_tasks:
        raise ValueError("Missing source tasks")
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, lowercase=True)
    vectors = vectorizer.fit_transform(original_tasks + external_tasks)
    scores = cosine_similarity(vectors[len(original_tasks) :], vectors[: len(original_tasks)]).max(
        axis=1
    )
    exact = len({t.casefold() for t in original_tasks} & {t.casefold() for t in external_tasks})
    return {
        "original_unique_tasks": len(original_tasks),
        "external_unique_tasks": len(external_tasks),
        "exact_casefolded_matches": exact,
        "max_lexical_cosine": float(scores.max()),
        "median_lexical_cosine": float(np.median(scores)),
        "counts_at_or_above": {str(x): int(sum(scores >= x)) for x in (0.2, 0.4, 0.6, 0.8)},
        "interpretation": "Lexical overlap only, and not proof of semantic independence.",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--original", type=Path, required=True)
    p.add_argument("--cohort", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    atomic_json(a.output, audit(a.original, a.cohort))
