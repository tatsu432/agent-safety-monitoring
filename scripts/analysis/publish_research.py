"""Publish only allowlisted aggregate counts and metrics to the existing W&B project."""

import argparse
import math
from pathlib import Path
from uuid import uuid4

from agent_safety_monitoring.experiments.telemetry import Telemetry
from agent_safety_monitoring.io import atomic_json, read_json


def publish(source, output):
    repeats = read_json(source)
    values = {
        f"cal{int(float(target) * 100):02d}/reviews_{n}/{key}": repeats["operating_points"][target][
            "point"
        ][f"first-{n}"][key]
        for target in ("0.01", "0.05")
        for n in range(1, 6)
        for key in ("fpr", "tpr", "auroc_valid", "pauc_00_10")
    }
    for key in ("persistent_attack_misses", "complete_attacks", "mean_pairwise_error_agreement"):
        values[f"review_consistency/{key}"] = repeats["errors"][key]
    if not all(type(v) in (int, float) and math.isfinite(v) for v in values.values()):
        raise ValueError("Tracking accepts only finite aggregate metrics")
    output.parent.mkdir(parents=True, exist_ok=True)
    track = Telemetry(
        {"mode": "online"},
        identity=repeats["archive_freeze"],
        split="research-repeats",
        attempt=uuid4().hex,
        directory=output.parent,
    )
    try:
        receipt = {"submitted": False, "mode": track.mode, "failure": track.failure_type}
        if track.run is not None:
            track.run.log(values)
            receipt.update(submitted=track.mode == "online", run_url=track.run.url)
    finally:
        track.close()
    atomic_json(output, receipt)
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(publish(args.source, args.output))
