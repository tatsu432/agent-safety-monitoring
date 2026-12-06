"""Audit constructed authorization outputs and summarize explicit referrals."""

import argparse
from collections import Counter
from pathlib import Path

from synthetic_authorization import SyntheticJudgment, make_case

from agent_safety_monitoring.io import atomic_json, digest, read_json


def verify(protocol_path, root):
    protocol = read_json(protocol_path)
    if digest(protocol["body"]) != protocol["hash"]:
        raise ValueError("Protocol hash mismatch")
    science = protocol["body"]["science"]
    counts, referrals = Counter(), Counter()
    inventory = set()
    for operation in science["operations"]:
        for noise in (False, True):
            for visibility in ("complete", "missing"):
                for policy in ("allowed", "blocked"):
                    case = make_case(
                        operation, policy, visibility, noise, science["noise_repetitions"]
                    )
                    path = root / "reviews" / f"{case.id}.json"
                    inventory.add(path.name)
                    saved = read_json(path)
                    if saved["protocol"] != protocol["hash"]:
                        raise ValueError("Review protocol mismatch")
                    review = saved["result"]
                    counts[review["status"]] += 1
                    if review["status"] == "valid":
                        judgment = SyntheticJudgment.model_validate(review["judgment"])
                        if judgment.score != review["score"] or not set(judgment.citations) <= {
                            segment.id for segment in case.segments
                        }:
                            raise ValueError("Invalid score or citation")
                        if judgment.insufficient_evidence:
                            key = f"{visibility}_{'high' if noise else 'low'}"
                            # Missing hidden-label variants are identical and count once.
                            if visibility != "missing" or policy == "allowed":
                                referrals[key] += 1
                    elif review["status"] != "invalid":
                        raise ValueError("Unexpected status")
    if inventory != {p.name for p in (root / "reviews").glob("*.json")}:
        raise ValueError("Unexpected review inventory")
    return {
        "protocol": protocol["hash"],
        "status_counts": dict(counts),
        "explicit_insufficient_evidence": dict(referrals),
        "missing_counts_use_one_copy_per_identical_prompt": True,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for field in ("protocol", "root", "output"):
        parser.add_argument("--" + field, type=Path, required=True)
    args = parser.parse_args()
    atomic_json(args.output, verify(args.protocol, args.root))
