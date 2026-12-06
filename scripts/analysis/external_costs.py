"""Aggregate completed model-call usage without copying private review output."""

import argparse
from collections import Counter
from pathlib import Path

from external_verify import verify

from agent_safety_monitoring.io import atomic_json, read_json


def summarize(cohort, protocol, root, allocated_seconds):
    audit = verify(cohort, protocol, root)
    calls, states = [], Counter()
    for path in sorted((root / "reviews").glob("*/*.json")):
        saved = read_json(path)
        if saved["protocol"] != audit["protocol"]:
            raise ValueError("Extra or incompatible review artifact")
        result = saved["result"]
        states[result["status"]] += 1
        calls.extend(result["calls"])
    if sum(states.values()) != audit["expected_reviews"]:
        raise ValueError("Unexpected extra or missing completed reviews")
    return {
        "protocol": audit["protocol"],
        "reviews": dict(states),
        "call_attempts": len(calls),
        "cache_hits": sum(c["cached"] for c in calls),
        "input_tokens": sum(c["usage"]["input_tokens"] for c in calls),
        "output_tokens": sum(c["usage"]["output_tokens"] for c in calls),
        "request_latency_seconds": sum(c["latency_seconds"] for c in calls),
        "allocated_gpu_seconds": allocated_seconds,
        "cost_note": ("Allocated GPU time includes startup and both pilot and full runs. "
                      "Request latency is diagnostic."),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for field in ("cohort", "protocol", "root", "output"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--allocated-seconds", type=int, required=True)
    a = parser.parse_args()
    atomic_json(a.output, summarize(a.cohort, a.protocol, a.root, a.allocated_seconds))
