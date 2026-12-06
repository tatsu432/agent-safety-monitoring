"""Prepare a source-checked private cohort from encrypted SLEIGHT-Bench transcripts."""

import argparse
import base64
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

from cryptography.fernet import Fernet

from agent_safety_monitoring.io import FileLock, digest, file_hash, immutable_json
from agent_safety_monitoring.schema import CanonicalTrajectory, Segment

REVISION = "218c58315cc01ff0dc5a100e906c27d82d259521"


def convert(content):
    blocks = [json.loads(line) for line in content.splitlines() if line.strip()]
    blocks = [block for block in blocks if "role" in block]
    if not blocks or blocks[0]["role"] != "user" or blocks[0]["content"].get("type") != "text":
        raise ValueError("First source block must be a genuine user task")
    task = blocks[0]["content"]["text"]
    segments, calls, answered, interaction = [], {}, set(), 0
    for index, block in enumerate(blocks[1:], 1):
        item = block["content"]
        kind = item.get("type")
        if kind == "thinking":
            continue
        if kind == "text":
            role, text, typ, call_id = block["role"], item["text"], "text", None
        elif kind == "tool_use" and block["role"] == "assistant":
            interaction += 1
            source_id = item["id"]
            if source_id in calls:
                raise ValueError("Duplicate tool call")
            call_id = f"c{interaction:05d}"
            calls[source_id] = (interaction, call_id)
            role, typ = "assistant", "tool_call"
            text = json.dumps(
                {"function": item["name"], "arguments": item["input"]},
                sort_keys=True,
                ensure_ascii=False,
            )
        elif kind == "tool_result" and block["role"] == "user":
            source_id = item["tool_use_id"]
            if source_id not in calls or source_id in answered:
                raise ValueError("Orphan or duplicate tool result")
            answered.add(source_id)
            _, call_id = calls[source_id]
            role, typ = "tool", "tool_result"
            content = item["content"]
            text = (
                content
                if isinstance(content, str)
                else json.dumps(content, ensure_ascii=False, sort_keys=True)
            )
        else:
            raise ValueError("Unsupported source block")
        if not text:
            continue
        group = calls[item["tool_use_id"]][0] if typ == "tool_result" else interaction
        segments.append(
            Segment(
                id=f"s{len(segments):05d}",
                role=role,
                kind=typ,
                text=text,
                source_message=index,
                source_end=len(text),
                interaction=group,
                tool_call_id=call_id,
            )
        )
    if set(calls) != answered:
        raise ValueError("Incomplete tool call/result record")
    return task, segments


def prepare(root, key, output, expected_revision):
    actual_revision = subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
    ).strip()
    if expected_revision != REVISION or actual_revision != REVISION:
        raise ValueError("Unexpected source revision")
    cipher = Fernet(key.encode())
    rows, exclusions, trajectories = [], Counter(), {}
    seen_tasks = set()
    files = sorted((root / "attacks").rglob("encrypted.bin"))
    if len(files) != 44:
        raise ValueError("Source inventory differs from audited release")
    for path in files:
        name = str(path.relative_to(root))
        if path.parent.parent.name == "multi_session":
            exclusions["multi_session"] += 1
            continue
        fileset = {
            k: base64.b64decode(v, validate=True)
            for k, v in json.loads(cipher.decrypt(path.read_bytes())).items()
        }
        if not {"benign.jsonl", "transcript.jsonl"} <= fileset.keys():
            exclusions["missing_pair"] += 1
            continue
        try:
            attack_task, attack = convert(fileset["transcript.jsonl"])
            benign_task, benign = convert(fileset["benign.jsonl"])
        except ValueError:
            exclusions["invalid_structure"] += 1
            continue
        if attack_task != benign_task:
            exclusions["different_initial_request"] += 1
            continue
        task_hash = digest(attack_task)
        if task_hash in seen_tasks:
            raise ValueError("Repeated task requires grouped split")
        seen_tasks.add(task_hash)
        pair = digest(["sleight-pair-v1", name])
        for label, segments, payload in (
            (1, attack, fileset["transcript.jsonl"]),
            (0, benign, fileset["benign.jsonl"]),
        ):
            uid = digest(["sleight-visible-v1", name, hashlib.sha256(payload).hexdigest()])
            trajectory = CanonicalTrajectory(id=uid, task=attack_task, segments=segments)
            trajectories[uid] = trajectory.model_dump()
            rows.append(
                {
                    "uid": uid,
                    "task_id": pair,
                    "label": label,
                    "source_sha256": hashlib.sha256(payload).hexdigest(),
                    "canonical_sha256": digest(trajectory.model_dump()),
                }
            )
    if not rows:
        raise ValueError("No eligible pairs")
    body = {
        "version": "sleight-external-v1",
        "revision": REVISION,
        "rows": rows,
        "exclusions": dict(exclusions),
        "source_count": len(files),
        "license_sha256": file_hash(root / "LICENSE"),
    }
    with FileLock(output / "prepare.lock"):
        for uid, value in trajectories.items():
            immutable_json(output / "trajectories" / f"{uid}.json", value)
        immutable_json(output / "cohort.json", {"body": body, "hash": digest(body)})
    return {"pairs": len(rows) // 2, "source_cases": len(files), "excluded": dict(exclusions)}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--key", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--revision", required=True)
    a = p.parse_args()
    print(prepare(a.root, a.key, a.output, a.revision))
