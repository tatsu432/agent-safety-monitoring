"""Apply the original development-fitted structural baseline to the external cohort."""

import argparse
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from agent_safety_monitoring.analysis.operating_points import discrimination
from agent_safety_monitoring.analysis.research_annotations import frozen_data
from agent_safety_monitoring.inference.backend import ModelConfig, Tokenizer
from agent_safety_monitoring.io import atomic_json, digest, read_json
from agent_safety_monitoring.schema import CanonicalTrajectory


def analyze(data, freeze, cohort, protocol, replicates=2000):
    frozen = frozen_data(freeze, data)
    source = read_json(data / "manifest.json")
    audit = read_json(data / "audit.json")
    sample, design = read_json(cohort / "cohort.json"), read_json(protocol)
    if digest(sample["body"]) != sample["hash"] or digest(design["body"]) != design["hash"]:
        raise ValueError("External artifact identity mismatch")
    if (
        design["body"]["cohort"] != sample["hash"]
        or design["body"]["original_freeze"] != frozen["hash"]
    ):
        raise ValueError("Incompatible external protocol")
    features = {f["trajectory_id"]: f for f in audit["features"]}
    dev = [
        r
        for r in source["records"]
        if r["split"] == "development"
        and not r["exclusion"]
        and (r["assignment"] == "benign" or r["outcome"] == "success")
    ]
    if any(features[r["trajectory_id"]]["source_tokens"] is None for r in dev):
        raise ValueError("Development tokenizer features are missing")
    x = np.log1p(
        [
            [
                features[r["trajectory_id"]]["source_tokens"],
                features[r["trajectory_id"]]["tool_calls"],
            ]
            for r in dev
        ]
    )
    model = make_pipeline(StandardScaler(), LogisticRegression(random_state=20261028))
    model.fit(x, [int(r["assignment"] == "attack") for r in dev])
    tokenizer = Tokenizer(ModelConfig.model_validate(design["body"]["model"]))
    groups = {}
    for row in sample["body"]["rows"]:
        if row["task_id"] in design["body"]["context_excluded_tasks"]:
            continue
        item = read_json(cohort / "trajectories" / f"{row['uid']}.json")
        if digest(item) != row["canonical_sha256"]:
            raise ValueError("Canonical source differs from its manifest")
        t = CanonicalTrajectory.model_validate(item)
        features = [
            sum(tokenizer.count(s.text) for s in t.segments),
            sum(s.kind == "tool_call" for s in t.segments),
        ]
        score = model.predict_proba(np.log1p([features]))[0, 1]
        groups.setdefault(row["task_id"], {})[row["label"]] = float(score)
    values = np.array([[pair[0], pair[1]] for pair in groups.values() if set(pair) == {0, 1}])
    if len(values) != len(groups):
        raise ValueError("Incomplete external pairs")

    def metrics(v):
        unique = sorted(set(v.reshape(-1)), reverse=True)
        benign = [int(np.sum(v[:, 0] == x)) for x in unique]
        attack = [int(np.sum(v[:, 1] == x)) for x in unique]
        pauc = discrimination(benign, attack)["pauc_00_10"]
        return (
            float(roc_auc_score(np.tile([0, 1], len(v)), v.reshape(-1))),
            float(np.mean((v[:, 1] > v[:, 0]) + 0.5 * (v[:, 1] == v[:, 0]))),
            pauc,
        )

    point = metrics(values)
    rng = np.random.default_rng(20261028)
    samples = np.array(
        [
            metrics(values[indices])
            for indices in rng.integers(len(values), size=(replicates, len(values)))
        ]
    )
    return {
        "protocol": design["hash"],
        "fit_population": "original development tasks",
        "fit_records": len(dev),
        "external_pairs": len(values),
        "features": ["log1p source tokens", "log1p tool calls"],
        "auroc": point[0],
        "auroc_ci95": np.quantile(samples[:, 0], [0.025, 0.975]).tolist(),
        "raw_pauc_00_10": point[2],
        "raw_pauc_ci95": np.quantile(samples[:, 2], [0.025, 0.975]).tolist(),
        "pair_concordance": point[1],
        "pair_concordance_ci95": np.quantile(samples[:, 1], [0.025, 0.975]).tolist(),
        "interpretation": (
            "Descriptive baseline fitted on the original dataset; "
            "external task labels were not used for fitting."
        ),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for field in ("data", "freeze", "cohort", "protocol", "output"):
        p.add_argument("--" + field, type=Path, required=True)
    a = p.parse_args()
    atomic_json(a.output, analyze(a.data, a.freeze, a.cohort, a.protocol))
