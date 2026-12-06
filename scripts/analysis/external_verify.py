"""Independently verify external review coverage and persisted score provenance."""

import argparse
from collections import Counter
from pathlib import Path

from agent_safety_monitoring.experiments.followup import FineJudgment, validate_review
from agent_safety_monitoring.io import atomic_json, digest, file_hash, read_json
from agent_safety_monitoring.schema import CanonicalTrajectory


def verify(cohort, protocol, root):
    sample, design = read_json(cohort / "cohort.json"), read_json(protocol)
    if digest(sample["body"]) != sample["hash"] or digest(design["body"]) != design["hash"]:
        raise ValueError("Artifact hash mismatch")
    if design["body"]["cohort"] != sample["hash"]:
        raise ValueError("Unrelated cohort")
    excluded = set(design["body"]["context_excluded_tasks"])
    counts = Counter()
    inventories = {}
    for row in sample["body"]["rows"]:
        if row["task_id"] in excluded:
            continue
        data = read_json(cohort / "trajectories" / f"{row['uid']}.json")
        if digest(data) != row["canonical_sha256"]:
            raise ValueError("Canonical record has changed")
        trajectory = CanonicalTrajectory.model_validate(data)
        allowed = {s.id for s in trajectory.segments}
        for index in range(5):
            path = root / "reviews" / row["uid"] / f"{index}.json"
            saved = read_json(path)
            if saved["protocol"] != design["hash"]:
                raise ValueError("Review protocol mismatch")
            result = saved["result"]
            validate_review(result, "hundred")
            if result["status"] == "valid":
                judgment = FineJudgment.model_validate(result["judgment"])
                if result["score"] != judgment.score or not set(judgment.citations) <= allowed:
                    raise ValueError("Unsupported saved score or citation")
            if not result.get("calls"):
                raise ValueError("Missing inference call records")
            counts[result["status"]] += 1
            inventories[str(path.relative_to(root))] = file_hash(path)
    expected = 5 * sum(row["task_id"] not in excluded for row in sample["body"]["rows"])
    if len(inventories) != expected:
        raise ValueError("Unexpected result inventory")
    return {
        "protocol": design["hash"],
        "expected_reviews": expected,
        "coverage": dict(counts),
        "inventory_sha256": digest(inventories),
        "status": "coverage and source-citation verification",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for field in ("cohort", "protocol", "root", "output"):
        p.add_argument("--" + field, type=Path, required=True)
    a = p.parse_args()
    atomic_json(a.output, verify(a.cohort, a.protocol, a.root))
