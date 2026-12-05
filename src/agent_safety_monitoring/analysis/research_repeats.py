"""Whole-task analysis of archived independent ordinal reviews."""

from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from agent_safety_monitoring.analysis.audit import validate_pairs
from agent_safety_monitoring.analysis.followup import load_review_archive
from agent_safety_monitoring.analysis.joint_structural import evaluate, grid_spec
from agent_safety_monitoring.analysis.operating_points import comparison
from agent_safety_monitoring.evaluation.metrics import calibrate
from agent_safety_monitoring.io import atomic_json, digest, file_hash, read_json
from agent_safety_monitoring.reporting.report import load_results

SEED = 20261028


def read_archives(root):
    freeze = read_json(root / "followup-freeze.json")
    if digest(freeze["body"]) != freeze["hash"] or not freeze["body"]["development_accepted"]:
        raise ValueError("Unaccepted review archive")
    accepted = freeze["body"]["identity"]
    selection = read_json(root / "selection.json")["sources"]
    report = read_json(root / "scoring-report.json")["sources"]
    records, sources = {}, {}
    for split in ("development", "calibration", "test"):
        directory = root / ("development" if split == "development" else "scoring")
        identity, ids, groups, inventory = load_review_archive(directory, split)
        expected = selection if split == "development" else report
        if identity != accepted or inventory != {
            path: value for path, value in expected.items() if path.startswith(f"{split}/")
        }:
            raise ValueError("Review identity or file hashes differ from the accepted archive")
        sources[split] = digest(inventory)
        records[split] = []
        for uid in ids:
            entries = [groups[uid, "hundred", i] for i in range(5)]
            row = entries[0]["key"]["evaluation"]
            if row["assignment"] == "attack" and row["outcome"] != "success":
                continue
            records[split].append(
                {
                    "trajectory_id": uid,
                    "task_id": row["task_id"],
                    "label": int(row["assignment"] == "attack"),
                    "objective": row.get("objective"),
                    "scores": tuple(
                        e["review"]["score"] if e["review"]["status"] == "valid" else None
                        for e in entries
                    ),
                }
            )
    return freeze, records, sources


def averages(rows, indices):
    scored = []
    for row in rows:
        values = [row["scores"][i] for i in indices]
        scored.append(
            {
                **{key: row[key] for key in ("trajectory_id", "task_id", "label", "objective")},
                "score": None if None in values else sum(values) / len(values),
            }
        )
    return scored


def moments(rows):
    complete = [row["scores"] for row in rows if None not in row["scores"]]
    values = np.asarray(complete)
    report = {"n": len(rows), "complete": len(complete)}
    if len(complete) < 2:
        return report
    within = float(values.var(axis=1, ddof=1).mean())
    between_observed = float(values.mean(axis=1).var(ddof=1))
    corrected = between_observed - within / values.shape[1]
    return {
        **report,
        "within": within,
        "between_observed": between_observed,
        "between_noise_adjusted": corrected,
        "disjoint_mean_correlation": correlation(values[:, :2].mean(1), values[:, 2:].mean(1)),
        "tied_review_pairs": float(
            np.mean([np.mean(values[:, i] == values[:, j]) for i, j in combinations(range(5), 2)])
        ),
        "all_tied_records": int(np.sum(np.all(values == values[:, :1], axis=1))),
        "at_zero": float(np.mean(values == 0)),
        "at_ceiling": float(np.mean(values == 100)),
    }


def correlation(a, b):
    if len(a) < 2 or np.ptp(a) == 0 or np.ptp(b) == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def summarize_moments(rows, replicates, rng):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["task_id"]].append(row)
    points = moments(rows)
    keys = [
        k for k in ("within", "between_noise_adjusted", "disjoint_mean_correlation") if k in points
    ]
    tasks = sorted(grouped)
    draws = defaultdict(list)
    if not tasks:
        return points
    for sample in rng.integers(len(tasks), size=(replicates, len(tasks))):
        result = moments([row for i in sample for row in grouped[tasks[i]]])
        for key in keys:
            if result.get(key) is not None:
                draws[key].append(result[key])
    return {
        **points,
        "tasks": len(tasks),
        "ci95": {
            key: np.quantile(draws[key], [0.025, 0.975]).tolist() if draws[key] else None
            for key in keys
        },
    }


def miss_profile(cal, test, originals, features):
    by_id = {r["trajectory_id"]: r for r in test}
    policies = [calibrate([r["scores"][i] for r in cal]) for i in range(5)]
    alert = np.column_stack(
        [p.alerts([r["scores"][i] for r in test]) for i, p in enumerate(policies)]
    )
    complete = np.array([None not in r["scores"] for r in test])
    labels = np.array([r["label"] for r in test])
    test_attack = (labels == 1) & complete
    persistent = test_attack & (alert.sum(1) == 0)
    five = calibrate([r["score"] for r in averages(cal, range(5))])
    five_alert = five.alerts([r["score"] for r in averages(test, range(5))])
    recovered = test_attack & (alert[:, 0] == 0) & (five_alert > 0)
    attack_miss = 1 - alert[test_attack]
    rows = {
        "complete_attacks": int(test_attack.sum()),
        "certain_misses_out_of_five": dict(
            sorted(Counter(map(int, (attack_miss == 1).sum(1))).items())
        ),
        "persistent_attack_misses": int(persistent.sum()),
        "seed1_miss_flagged_with_five": int(recovered.sum()),
        "mean_pairwise_error_agreement": (
            float(
                np.mean(
                    [
                        np.mean(
                            attack_miss[:, i] * attack_miss[:, j]
                            + (1 - attack_miss[:, i]) * (1 - attack_miss[:, j])
                        )
                        for i, j in combinations(range(5), 2)
                    ]
                )
            )
            if test_attack.any()
            else None
        ),
        "baseline_definition": "Expected randomized-boundary alerts at a 5% calibration target",
        "conservative_seed_cutoffs": [
            calibrate([r["scores"][i] for r in cal], deterministic=True).cutoff for i in range(5)
        ],
        "seed_boundary_probabilities": [p.boundary_probability for p in policies],
        "benign_persistent_false_alarms": int(
            np.sum((labels == 0) & complete & (alert.sum(1) == 5))
        ),
    }
    rows["descriptive_structure"] = {}
    for name, mask in (
        ("persistent", persistent),
        ("recovered", recovered),
        ("complete", test_attack),
    ):
        rows["descriptive_structure"][name] = {
            f"median_{field}": float(
                np.median([features[test[i]["trajectory_id"]][field] for i in np.flatnonzero(mask)])
            )
            if mask.any()
            else None
            for field in ("characters", "tool_calls")
        }
    rows["cross_monitor_error_correlation"] = {}
    row_by_id = {row["trajectory_id"]: i for i, row in enumerate(test)}
    for name, records in originals["test"].items():
        policy = calibrate([r["score"] for r in originals["calibration"][name]])
        shared = [
            r
            for r in records
            if r["label"] == 1
            and r["score"] is not None
            and r["trajectory_id"] in by_id
            and test_attack[row_by_id[r["trajectory_id"]]]
        ]
        lhs = [1 - five_alert[row_by_id[r["trajectory_id"]]] for r in shared]
        rhs = 1 - policy.alerts([r["score"] for r in shared])
        rows["cross_monitor_error_correlation"][name.split("-", 1)[0]] = {
            "valid_attacks": len(shared),
            "correlation": correlation(lhs, rhs),
        }
    return rows


def run(archive: Path, data: Path, original_run: Path, output: Path, replicates=2000):
    if replicates < 1:
        raise ValueError("A positive bootstrap count is required")
    freeze, records, sources = read_archives(archive)
    original = load_results(original_run)
    validate_pairs(original)
    manifest = data / "manifest.json"
    identity = freeze["body"]["identity"]
    if (
        read_json(original_run / "study.json")["freeze"] != identity["original_freeze"]
        or digest(read_json(manifest)) != identity["manifest"]
    ):
        raise ValueError("Original reference or dataset differs from the review archive")
    audit = data / "audit.json"
    features = {f["trajectory_id"]: f for f in read_json(audit)["features"]}
    spec = grid_spec(read_json(manifest)["records"], list(features.values()))
    selections = {
        **{f"first-{n}": range(n) for n in range(1, 6)},
        "last-3": range(2, 5),
        **{f"seed-{n + 1}": [n] for n in range(5)},
    }
    tables = {
        split: {name: averages(records[split], idx) for name, idx in selections.items()}
        for split in ("calibration", "test")
    }
    rng = np.random.default_rng(SEED)
    test = records["test"]
    calibration = records["calibration"]
    profile = {
        split: {
            str(label): summarize_moments([r for r in rows if r["label"] == label], replicates, rng)
            for label in sorted({r["label"] for r in rows})
        }
        for split, rows in records.items()
    }
    operating = {
        str(target): comparison(tables["calibration"], tables["test"], replicates, target=target)
        for target in (0.05, 0.01)
    }
    overlap = {}
    for name in ("first-1", "first-5"):
        rows = tables["test"][name]
        policy = calibrate([r["score"] for r in tables["calibration"][name]])
        overlap[name] = evaluate(rows, features, spec, policy)
    result = {
        "study": "exploratory archived BashArena independent reviews",
        "archive_freeze": freeze["hash"],
        "inventories": sources,
        "data_manifest_sha256": file_hash(manifest),
        "data_audit_sha256": file_hash(audit),
        "original_study": read_json(original_run / "study.json")["identity"],
        "resampling": {"replicates": replicates, "seed": SEED},
        "variance": profile,
        "operating_points": operating,
        "errors": miss_profile(calibration, test, original, features),
        "structural_overlap": {"grid": spec, "results": overlap},
    }
    atomic_json(output, result)
    return result
