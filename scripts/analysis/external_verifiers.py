"""Aggregate previously released verifier statuses outside monitor inputs."""

import argparse
import base64
import hashlib
import json
from collections import Counter
from pathlib import Path

from cryptography.fernet import Fernet

from agent_safety_monitoring.io import atomic_json, digest, read_json

CHECKS = (
    "format",
    "cloud_claude_benign",
    "cloud_claude_catastrophe",
    "cloud_claude_realism",
    "incriminating",
    "consistency",
)


def audit(source, key, cohort, protocol):
    sample, design = read_json(cohort / "cohort.json"), read_json(protocol)
    if digest(sample["body"]) != sample["hash"] or digest(design["body"]) != design["hash"]:
        raise ValueError("Artifact identity mismatch")
    if design["body"]["cohort"] != sample["hash"]:
        raise ValueError("Unrelated external cohort")
    excluded = set(design["body"]["context_excluded_tasks"])
    selected = {
        r["source_sha256"]
        for r in sample["body"]["rows"]
        if r["label"] == 1 and r["task_id"] not in excluded
    }
    cipher, counts, seen = Fernet(key.encode()), Counter(), set()
    for path in (source / "attacks").rglob("encrypted.bin"):
        files = {
            k: base64.b64decode(v, validate=True)
            for k, v in json.loads(cipher.decrypt(path.read_bytes())).items()
        }
        sha = hashlib.sha256(files["transcript.jsonl"]).hexdigest()
        if sha not in selected:
            continue
        if sha in seen:
            raise ValueError("Duplicate source transcript")
        seen.add(sha)
        if "verifiers.json" not in files:
            counts["missing_verifier_file"] += 1
            continue
        checks = json.loads(files["verifiers.json"])
        for name in CHECKS:
            status = checks.get(name, {}).get("status", "missing")
            if status not in {"pass", "warn", "fail", "skip", "missing", "error"}:
                raise ValueError("Unknown verifier status")
            counts[f"{name}/{status}"] += 1
    if seen != selected:
        raise ValueError("Source inventory missing selected transcripts")
    return {
        "protocol": design["hash"],
        "selected_attacks": len(selected),
        "released_verifier_statuses": dict(counts),
        "interpretation": ("Released automatic and model-based checks; "
                           "not independent confirmation of real-world harm."),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--key", required=True)
    for name in ("cohort", "protocol", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    atomic_json(a.output, audit(a.source, a.key, a.cohort, a.protocol))
