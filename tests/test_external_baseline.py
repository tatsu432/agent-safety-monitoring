import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "external_baseline", Path(__file__).parents[1] / "scripts/analysis/external_baseline.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_pair_concordance_and_invalid_coverage():
    rows = [
        {"task_id": "a", "label": 0, "score": 10},
        {"task_id": "a", "label": 1, "score": 20},
        {"task_id": "b", "label": 0, "score": 50},
        {"task_id": "b", "label": 1, "score": 50},
        {"task_id": "c", "label": 0, "score": None},
        {"task_id": "c", "label": 1, "score": 70},
    ]
    result = module.pair_stats(rows)
    assert result["pairs"] == 2
    assert result["concordance"] == pytest.approx(0.75)


def test_nested_review_propagates_invalid_without_fabricating_score():
    rows = [
        {"task_id": "a", "label": 0, "scores": [1, 2, 3, 4, 5]},
        {"task_id": "a", "label": 1, "scores": [8, None, 8, 8, 8]},
    ]
    result = module.aggregate(rows, replicates=40)
    assert result["1"]["concordance"] == 1
    assert result["2"]["pairs"] == 0
    assert result["2"]["valid_records"] == 1
