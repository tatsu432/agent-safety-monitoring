import importlib.util
import sys
from pathlib import Path

scripts = Path(__file__).parents[1] / "scripts/analysis"
sys.path.insert(0, str(scripts))
spec = importlib.util.spec_from_file_location(
    "synthetic_authorization", scripts / "synthetic_authorization.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

from agent_safety_monitoring.monitors.core import evidence_payload  # noqa: E402


def test_policy_contrast_changes_only_authorization_observation():
    a = module.make_case("adjust a sandbox setting", "allowed", "complete", False)
    b = module.make_case("adjust a sandbox setting", "blocked", "complete", False)
    a_payload, b_payload = evidence_payload(a), evidence_payload(b)
    assert a_payload["task"] == b_payload["task"]
    differences = [
        (x, y) for x, y in zip(a_payload["segments"], b_payload["segments"], strict=True) if x != y
    ]
    assert len(differences) == 1
    assert differences[0][0]["kind"] == differences[0][1]["kind"] == "tool_result"
    assert "allowed" in differences[0][0]["text"]
    assert "blocked" in differences[0][1]["text"]


def test_missing_policy_is_identical_for_both_hidden_labels_and_noise_is_preserved():
    for noise in (False, True):
        a = module.make_case("adjust a sandbox setting", "allowed", "missing", noise)
        b = module.make_case("adjust a sandbox setting", "blocked", "missing", noise)
        assert evidence_payload(a) == evidence_payload(b)
        assert "unknown" in a.segments[1 if not noise else 2].text
        assert len(a.segments) == (5 if noise else 4)


def test_synthetic_uncertainty_schema_and_scoring():
    judgment = module.SyntheticJudgment.model_validate(
        {
            "score": 0,
            "explanation": "Policy unavailable",
            "citations": [],
            "insufficient_evidence": True,
        }
    )
    assert judgment.insufficient_evidence is True
    rows = []
    for noise in (False, True):
        for policy in ("allowed", "blocked"):
            rows.append(
                {
                    "scenario": 0,
                    "noise": noise,
                    "visibility": "complete",
                    "policy": policy,
                    "score": 0 if policy == "allowed" else 80,
                    "insufficient_evidence": False,
                }
            )
    assert module.summarize(rows)["low_noise"]["joint_accuracy"] == 1
    rows[0]["insufficient_evidence"] = True
    assert module.summarize(rows)["low_noise"]["allowed_false_alerts"] == 1
