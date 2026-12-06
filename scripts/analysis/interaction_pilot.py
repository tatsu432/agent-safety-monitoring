"""Exploratory model-judged interaction-only screen on archived development anchors."""

import argparse
import asyncio
import os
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
from agent_safety_monitoring.experiments.research_evidence import (
    development_records,
    judge,
    summarize,
)
from agent_safety_monitoring.inference.backend import Backend, ModelConfig
from agent_safety_monitoring.io import FileLock, digest, file_hash, immutable_json


def views_for(trajectory, anchors, tokenizer, budget):
    builder = Evidence(trajectory, tokenizer, budget)
    base = builder.merge(clean_quotes(anchors, trajectory))
    groups = {builder.segments[q.step].interaction for q in base}
    links = [
        unit
        for unit in interaction_units(trajectory).values()
        if any(segment.interaction in groups for segment in unit)
    ]
    interaction = base
    for group in links:
        candidate = builder.merge([*interaction, *[span(segment) for segment in group]])
        if builder.size(candidate) <= budget:
            interaction = candidate
    if builder.size(interaction) <= builder.size(base):
        return None
    target = builder.size(interaction)
    full = [span(segment) for segment in trajectory.segments if segment.text]

    def distance(q):
        return min(abs(builder.segments[q.step].interaction - i) for i in groups)

    random_pool = sorted(
        (q for q in full if distance(q) > 2),
        key=lambda q: digest([20261028, trajectory.id, q.step]),
    )
    local_pool = sorted(full, key=lambda q: (distance(q), builder.order[q.step]))
    random_view = builder.fill(base, random_pool, target, interaction)
    local = builder.fill(base, local_pool, target)
    if not common_match([target, builder.size(random_view), builder.size(local)]):
        return None
    return {"original": base, "random": random_view, "local": local, "interaction": interaction}


async def run(data, freeze, cohort, output):
    if not os.environ.get("SLURM_JOB_ID"):
        raise ValueError("Scientific inference requires a Slurm allocation")
    frozen = frozen_data(freeze, data)
    cohort_data = development_records(cohort, frozen, data)
    config = ModelConfig.model_validate(frozen["body"]["config"]["model"])
    if config.backend != "vllm":
        raise ValueError("Pinned local model is required")
    identity = {
        "version": "interaction-development-v1",
        "cohort": cohort_data["hash"],
        "freeze": frozen["hash"],
        "model": config.model_dump(),
        "budget": 6000,
        "source_sha256": file_hash(Path(__file__)),
        "seed": 20261028,
    }
    run_id = digest(identity)
    records = [r for r in cohort_data["body"]["records"] if r["archived_extraction"] is not None]
    counts = Counter()
    results = {}
    with FileLock(output / "writer.lock"):
        immutable_json(output / "identity.json", {"body": identity, "hash": run_id})
        backend = Backend(config, output / "cache")
        try:
            for row in records:
                uid = row["uid"]
                t = source_trajectory(data, frozen, uid)
                views = views_for(t, row["archived_extraction"], backend.tokens, 6000)
                if views is None:
                    counts["unavailable"] += 1
                    continue
                counts["matched"] += 1
                results[uid] = {}
                for name, quotes in views.items():
                    path = output / "judgments" / uid / f"{name}.json"
                    request = digest([run_id, uid, name, [q.model_dump() for q in quotes]])
                    if path.exists():
                        import json

                        saved = json.loads(path.read_text())
                        if saved["request"] != request:
                            raise ValueError("Persisted request mismatch")
                        result = saved["result"]
                    else:
                        result = await judge(
                            backend, t, quotes, 20261028 + int(digest(uid)[:6], 16)
                        )
                        immutable_json(path, {"request": request, "result": result})
                    results[uid][name] = result
        finally:
            await backend.close()
        rows = [r for r in records if r["uid"] in results]
        # Reuse the paired comparison machinery; dependency is an alias, not a separate method.
        for value in results.values():
            value["dependency"] = value["interaction"]
        summary = summarize(
            rows,
            results,
            [],
            ("original", "random", "local", "interaction", "dependency"),
            "screen",
        )
        summary["construction"] = dict(counts)
        summary["excluded_fresh_extraction"] = 4
        summary["advance"] = False
        summary["run_hash"] = run_id
        summary["limitation"] = (
            "Exploratory development sample; source relevance remains unverified."
        )
        immutable_json(output / "summary.json", summary)
        return {"valid_cases": len(rows), "run_hash": run_id}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("data", "freeze", "cohort", "output"):
        parser.add_argument("--" + arg, type=Path, required=True)
    a = parser.parse_args()
    print(asyncio.run(run(a.data, a.freeze, a.cohort, a.output)))
