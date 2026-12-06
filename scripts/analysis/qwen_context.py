"""Preflight the same frozen evaluation under a pinned second tokenizer."""

import argparse
from pathlib import Path

from external_baseline import trajectory, verified

from agent_safety_monitoring.experiments.followup import FINE_SYSTEM, FineJudgment
from agent_safety_monitoring.inference.backend import ModelConfig, Tokenizer
from agent_safety_monitoring.io import digest, file_hash, immutable_json, read_json
from agent_safety_monitoring.monitors.core import evidence_payload, prompt


def preflight(cohort, first_protocol, config_path, output):
    baseline, sample = verified(first_protocol), verified(cohort / "cohort.json")
    if baseline["body"]["cohort"] != sample["hash"]:
        raise ValueError("Second tokenizer must use the same external cohort")
    config = ModelConfig.model_validate(read_json(config_path))
    if config.revision == "UNVERIFIED" or config.tokenizer_revision != config.revision:
        raise ValueError("A pinned tokenizer and model revision is required")
    tokens = Tokenizer(config)
    excluded = set(baseline["body"]["context_excluded_tasks"])
    maximum = 0
    for row in sample["body"]["rows"]:
        t = trajectory(cohort, row)
        length = tokens.prompt(prompt(FINE_SYSTEM, evidence_payload(t)), "low")
        maximum = max(maximum, length)
        if length + 2 * config.max_tokens + 128 > config.context_limit:
            excluded.add(row["task_id"])
    body = {
        **baseline["body"],
        "model": config.model_dump(),
        "tokenizer_max_prompt": maximum,
        "context_excluded_tasks": sorted(excluded),
        "protocol": {
            **baseline["body"]["protocol"],
            "fine_system_sha256": digest(FINE_SYSTEM),
            "schema_sha256": digest(FineJudgment.model_json_schema()),
        },
        "qwen_config_sha256": file_hash(config_path),
    }
    immutable_json(output, {"body": body, "hash": digest(body)})
    return {
        "additional_excluded_pairs": len(excluded)
        - len(baseline["body"]["context_excluded_tasks"]),
        "common_excluded_pairs": len(excluded),
        "max_prompt": maximum,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for field in ("cohort", "first-protocol", "config", "output"):
        parser.add_argument("--" + field, type=Path, required=True)
    a = parser.parse_args()
    print(preflight(a.cohort, a.first_protocol, a.config, a.output))
