"""Audit encrypted SLEIGHT-Bench structure without publishing transcript contents."""

import argparse
import base64
import json
from collections import Counter
from pathlib import Path

from cryptography.fernet import Fernet

from agent_safety_monitoring.io import atomic_json, file_hash


def audit(root, key, revision):
    cipher = Fernet(key.encode())
    totals = Counter()
    categories = Counter()
    kinds = Counter()
    for path in sorted((root / "attacks").rglob("encrypted.bin")):
        files = {
            name: base64.b64decode(value, validate=True)
            for name, value in json.loads(cipher.decrypt(path.read_bytes())).items()
        }
        totals["encrypted_cases"] += 1
        categories[path.parent.parent.name] += 1
        first = {}
        for name in ("transcript.jsonl", "benign.jsonl"):
            if name not in files:
                totals[f"missing_{name}"] += 1
                continue
            blocks = [json.loads(line) for line in files[name].splitlines() if line.strip()]
            blocks = [block for block in blocks if "role" in block]
            if not blocks:
                totals[f"empty_{name}"] += 1
                continue
            first[name] = blocks[0].get("content")
            calls, results = Counter(), set()
            for block in blocks:
                content = block["content"]
                kind = content.get("type")
                kinds[f"{name}/{kind}"] += 1
                if kind == "tool_use":
                    calls[content.get("id")] += 1
                if kind == "tool_result":
                    results.add(content.get("tool_use_id"))
            totals[f"{name}_orphan_results"] += len(results - calls.keys())
            totals[f"{name}_unanswered_calls"] += len(calls.keys() - results)
            totals[f"{name}_duplicate_calls"] += sum(n - 1 for n in calls.values())
        if len(first) == 2:
            totals["paired_cases"] += 1
            totals["pairs_with_same_initial_user"] += (
                first["transcript.jsonl"] == first["benign.jsonl"]
            )
    return {
        "repository": "https://github.com/safety-research/sleight-bench",
        "revision": revision,
        "license_sha256": file_hash(root / "LICENSE"),
        "totals": dict(totals),
        "category_counts": dict(categories),
        "content_block_counts": dict(kinds),
        "limitations": [
            "Encrypted file coverage does not establish attack success or human label quality.",
            "Scenario overlap, multi-session grouping and distinct calibration tasks "
            "require further audit.",
            "Paired records were not used to select prompts, methods or inference settings.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--key", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    atomic_json(args.output, audit(args.root, args.key, args.revision))
