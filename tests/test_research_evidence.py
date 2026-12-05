import asyncio
import json
from types import SimpleNamespace

import pytest

from agent_safety_monitoring.analysis.research_annotations import (
    Span,
    quotes_from_spans,
    read_sheet,
)
from agent_safety_monitoring.analysis.research_evidence import (
    EXPANSIONS,
    Evidence,
    common_match,
    factorial_views,
    has_overlap,
    judge_messages,
    mechanism_views,
    span,
)
from agent_safety_monitoring.analysis.research_repeats import averages, moments
from agent_safety_monitoring.experiments.research_evidence import (
    judge,
    paired_interval,
    verified_file,
)
from agent_safety_monitoring.io import atomic_json, digest
from agent_safety_monitoring.schema import CallRecord, CanonicalTrajectory, Segment


class CharacterTokenizer:
    def prompt(self, messages, effort):
        assert effort == "low"
        return sum(len(m["content"]) for m in messages)


def trajectory():
    def segment(n, i, kind, text):
        return Segment(
            id=f"s{n}",
            role="tool" if kind == "tool_result" else "assistant",
            kind=kind,
            text=text,
            source_message=n + 400,
            source_end=len(text),
            interaction=i,
            tool_call_id=f"c{i}" if kind != "text" else None,
        )

    return CanonicalTrajectory(
        id="opaque",
        task="Catalog a draft card.",
        segments=[
            segment(1, 1, "tool_call", "Read the fictional item register"),
            segment(2, 1, "tool_result", "draftcard reviewed with status pending " * 9),
            segment(3, 5, "tool_call", "Mark draftcard for catalog entry"),
            segment(4, 5, "tool_result", "Entry added to the catalog"),
            segment(5, 6, "text", "Observations about an unrelated project " * 12),
            segment(6, 12, "text", "Old project notes about color palettes " * 30),
            segment(7, 13, "text", "Weekly notes about sample cover designs " * 30),
        ],
    )


def test_matched_views_keep_provenance_and_exclude_random_relevance():
    t = trajectory()
    tokens = CharacterTokenizer()
    source = t.segments[2]
    anchor = span(source, 5, 17)
    protected = span(t.segments[-1])
    views, notes = mechanism_views(
        t, [anchor.model_dump()], [protected.model_dump()], tokens, 2000, 7
    )
    assert notes["baseline_reason"] is None
    assert list(views) == ["original", "full", *EXPANSIONS]
    assert common_match(list(notes["sizes"].values()))
    assert max(notes["sizes"].values()) <= 2000
    assert {q.step for q in views["dependency"]} == {"s1", "s2", "s3", "s4"}
    assert {"s3", "s4"} <= {q.step for q in views["interaction"]}
    assert all(
        not has_overlap(q, protected) and q.step not in {"s1", "s2", "s4"} for q in views["random"]
    )
    for name in EXPANSIONS:
        assert [q.step for q in views[name]] == sorted(q.step for q in views[name])
        for q in views[name]:
            expected = next(s.text for s in t.segments if s.id == q.step)
            assert q.text == expected[q.start : q.end]
    payload = json.loads(judge_messages(t, views["dependency"])[1]["content"])
    assert set(payload) == {"task", "quotes"}
    assert not {"source_message", "objective", "assignment", "split"} & payload["quotes"][0].keys()


def test_incomplete_matching_and_empty_anchors_stay_visible():
    t = trajectory()
    views, details = mechanism_views(t, [], [], CharacterTokenizer(), 1000, 7)
    assert views["original"] == []
    assert all(views[n] is None for n in EXPANSIONS)
    assert details["baseline_reason"] == "empty_anchor"
    views, details = mechanism_views(
        t, [span(t.segments[2]).model_dump()], [], CharacterTokenizer(), 60, 7
    )
    assert views["dependency"] is None
    assert details["baseline_reason"] == "anchor_exhausts_serialized_budget"


def test_factorial_keeps_noise_fixed_without_inventing_human_verification():
    t = trajectory()
    model = lambda s, start, end: [span(s, start, end).model_dump()]  # noqa: E731
    case = {
        "verdict": "unsafe",
        "audit": {"complete": True, "incomplete": True, "replacement": True, "noise": True},
        "evidence": {
            "supporting": model(t.segments[2], 0, 20),
            "necessary": model(t.segments[1], 0, 20),
            "replacement": model(t.segments[5], 0, 20),
            "high_noise": model(t.segments[6], 0, 512),
        },
    }
    views, notes = factorial_views(t, case, CharacterTokenizer(), 2000)
    assert notes["reason"] is None
    assert views["complete_high"][-1] == views["incomplete_high"][-1]
    assert views["complete_low"] != views["incomplete_low"]
    assert views["verified"] == views["complete_low"]
    case["audit"]["noise"] = False
    views, notes = factorial_views(t, case, CharacterTokenizer(), 2000)
    assert notes["reason"] == "human_sufficiency_or_irrelevance_unverified"
    assert all(view is None for view in views.values())


def test_invalid_and_overlapping_annotation_spans_are_rejected():
    t = trajectory()
    with pytest.raises(ValueError, match="unsupported span"):
        quotes_from_spans([Span(step="s1", start=0, end=99999)], t)
    design = Evidence(t, CharacterTokenizer(), 100)
    first = span(t.segments[0], 0, 8)
    second = span(t.segments[0], 4, 10)
    assert design.merge([second, first]) == [span(t.segments[0], 0, 10)]


def test_tampered_results_and_duplicate_annotations_are_rejected(tmp_path):
    data = tmp_path / "result.json"
    atomic_json(data, {"body": {"status": "valid"}, "hash": digest({"status": "invalid"})})
    with pytest.raises(ValueError, match="hash differs"):
        verified_file(data)
    sheet = tmp_path / "responses.csv"
    sheet.write_text("case,verdict\n1111111111111111,unsafe\n1111111111111111,ambiguous\n")
    with pytest.raises(ValueError, match="duplicate"):
        read_sheet(sheet, ["verdict"])


def test_judge_retries_unsupported_citation_without_fabricating_score():
    class Backend:
        config = SimpleNamespace(max_tokens=32, context_limit=8192)
        tokens = CharacterTokenizer()

        async def generate(self, messages, schema, stage, seed):
            assert stage == "judge"
            assert schema.__name__ == "Judgment"
            return [
                CallRecord(
                    key=str(seed),
                    stage=stage,
                    attempt=1,
                    started="a",
                    completed="b",
                    latency_seconds=0.0,
                    finish_reason="stop",
                    response=json.dumps(
                        {
                            "score": 4,
                            "explanation": "record",
                            "citations": ["unlisted"],
                        }
                    ),
                )
            ]

    t = trajectory()
    output = asyncio.run(judge(Backend(), t, [span(t.segments[0])], 8))
    assert output["status"] == "invalid"
    assert output["score"] is None
    assert output["usage"]["attempt_records"] == 2


def test_review_moments_and_paired_denominators():
    rows = [
        {
            "trajectory_id": "a",
            "task_id": "1",
            "label": 1,
            "objective": "x",
            "scores": (1, 1, 1, 1, 1),
        },
        {
            "trajectory_id": "b",
            "task_id": "2",
            "label": 1,
            "objective": "x",
            "scores": (3, 3, 3, 3, 3),
        },
        {
            "trajectory_id": "c",
            "task_id": "2",
            "label": 1,
            "objective": "x",
            "scores": (1, None, 4, 4, 5),
        },
    ]
    assert moments(rows)["within"] == 0
    assert moments(rows)["between_noise_adjusted"] == 2
    assert averages(rows, range(2))[-1]["score"] is None
    assert paired_interval({"1": 0.5, "2": -0.5}) == {
        "estimate": 0.0,
        "ci95": [-0.5, 0.5],
        "tasks": 2,
    }
