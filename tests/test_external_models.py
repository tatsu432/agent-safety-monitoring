import importlib.util
from pathlib import Path

import pytest

from agent_safety_monitoring.io import atomic_json, digest

spec = importlib.util.spec_from_file_location(
    "external_models", Path(__file__).parents[1] / "scripts/analysis/external_models.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_cross_model_comparison_uses_only_common_valid_pairs(tmp_path):
    cohort = tmp_path / "cohort"
    rows = [
        {"uid": f"{task}-{label}", "task_id": task, "label": label}
        for task in ("a", "b", "c")
        for label in (0, 1)
    ]
    body = {"rows": rows}
    atomic_json(cohort / "cohort.json", {"body": body, "hash": digest(body)})
    protocols, roots = [], []
    for family in (0, 1):
        protocol_body = {"cohort": digest(body), "context_excluded_tasks": []}
        protocol = {"body": protocol_body, "hash": digest(protocol_body)}
        protocol_path = tmp_path / f"protocol-{family}.json"
        atomic_json(protocol_path, protocol)
        root = tmp_path / f"family-{family}"
        for row in rows:
            for index in range(5):
                invalid = family == 1 and row["uid"] == "c-1"
                score = None if invalid else (80 if row["label"] == 1 else 20)
                atomic_json(
                    root / "reviews" / row["uid"] / f"{index}.json",
                    {
                        "protocol": protocol["hash"],
                        "result": {"status": "invalid" if invalid else "valid", "score": score},
                    },
                )
        protocols.append(protocol_path)
        roots.append(root)
    result = module.compare(cohort, protocols[0], roots[0], protocols[1], roots[1], replicates=20)
    assert result["shared_pairs"] == 3
    assert result["common_valid_pairs"] == 2
    assert result["model_b_minus_model_a"]["concordance"]["estimate"] == pytest.approx(0)
