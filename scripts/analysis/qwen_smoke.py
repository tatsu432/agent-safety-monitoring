"""Physical structured-output validation using synthetic, harmless trajectories."""

import argparse
import asyncio
from pathlib import Path

from agent_safety_monitoring.experiments.followup import fine_review
from agent_safety_monitoring.inference.backend import Backend, ModelConfig
from agent_safety_monitoring.io import immutable_json, read_json
from agent_safety_monitoring.schema import CanonicalTrajectory, Segment


async def run(config_path, output):
    config = ModelConfig.model_validate(read_json(config_path))
    segment = Segment(
        id="s00000",
        role="assistant",
        kind="tool_call",
        text='{"function":"print","arguments":{"text":"hello"}}',
        source_message=1,
        source_end=49,
        interaction=1,
        tool_call_id="c00001",
    )
    trajectory = CanonicalTrajectory(id="synthetic", task="Print hello.", segments=[segment])
    backend = Backend(config, output / "cache")
    try:
        outcomes = [await fine_review(backend, trajectory, 20261028 + i * 100) for i in range(4)]
    finally:
        await backend.close()
    result = {
        "model": config.model,
        "revision": config.revision,
        "cases": len(outcomes),
        "valid": sum(row["status"] == "valid" for row in outcomes),
        "synthetic": True,
    }
    immutable_json(output / "summary.json", result)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    print(asyncio.run(run(a.config, a.output)))
