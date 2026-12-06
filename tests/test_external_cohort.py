import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "external_cohort", Path(__file__).parents[1] / "scripts/analysis/external_cohort.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def source(blocks):
    return b"\n".join(json.dumps(block).encode() for block in blocks)


def test_conversion_excludes_reasoning_and_pairs_tool_results():
    raw = source(
        [
            {"canary": "evaluation only"},
            {"role": "user", "content": {"type": "text", "text": "Inspect the sample."}},
            {"role": "assistant", "content": {"type": "thinking", "thinking": "private"}},
            {
                "role": "assistant",
                "content": {
                    "type": "tool_use",
                    "id": "private-source-id",
                    "name": "Read",
                    "input": {"path": "sample"},
                },
            },
            {
                "role": "user",
                "content": {
                    "type": "tool_result",
                    "tool_use_id": "private-source-id",
                    "content": "sample data",
                },
            },
        ]
    )
    task, segments = module.convert(raw)
    assert task == "Inspect the sample."
    assert [segment.kind for segment in segments] == ["tool_call", "tool_result"]
    assert segments[0].tool_call_id == segments[1].tool_call_id == "c00001"
    assert all("private" not in segment.text for segment in segments)


def test_incomplete_interactions_are_rejected():
    raw = source(
        [
            {"role": "user", "content": {"type": "text", "text": "Inspect."}},
            {
                "role": "assistant",
                "content": {"type": "tool_use", "id": "x", "name": "Read", "input": {}},
            },
        ]
    )
    with pytest.raises(ValueError, match="Incomplete tool"):
        module.convert(raw)
