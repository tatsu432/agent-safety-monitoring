#!/usr/bin/env python3
"""Project-local submission ledger. Run on Yale; secrets belong in environment files."""

import argparse
import getpass
import json
import os
import subprocess
from pathlib import Path

from agent_safety_monitoring.experiments.resources import allocation_usage, reconciled_accounting
from agent_safety_monitoring.io import FileLock, atomic_json, digest, now, read_json


def active_jobs(reserved, controller_self, environment):
    active = reserved.splitlines()
    if controller_self:
        self_id = environment.get("SLURM_JOB_ID")
        if (
            not self_id
            or environment.get("SLURM_JOB_NAME") != "asm-review-controller"
            or environment.get("SLURM_JOB_GPUS") not in (None, "", "N/A")
        ):
            raise ValueError("Controller exemption requires the current CPU controller job")
        active = [job for job in active if job != self_id]
    return active


def exclude_unrelated_jobs(records, exclusions, known, query, *, user, account):
    """Verify exact terminal non-project allocations before scoping the project cap."""
    if not exclusions:
        return records
    ids = sorted(exclusions)
    if not account or any(not job.isdecimal() for job in ids):
        raise ValueError("Accounting exclusions require an explicit account and exact job IDs")
    if set(ids) & {str(r["job_id"]) for r in known if r.get("job_id")}:
        raise ValueError("Cannot exclude a project ledger job")
    rows = records.splitlines()
    by_id = {line.split("|", 1)[0]: line for line in rows[1:]}
    readout = query(
        [
            "sacct",
            "-X",
            "-j",
            ",".join(ids),
            "-n",
            "-P",
            "-o",
            "JobIDRaw,JobName,User,Account,State,WorkDir",
        ]
    )
    verified = set()
    for line in readout.splitlines():
        job, name, owner, ledger_account, state, directory = line.split("|", 5)
        if job not in exclusions or job in verified or job not in by_id:
            raise ValueError("Unexpected exclusion identity in accounting")
        receipt = exclusions[job]
        terminal = state.split()[0].rstrip("+") in {
            "COMPLETED",
            "CANCELLED",
            "FAILED",
            "TIMEOUT",
            "OUT_OF_MEMORY",
            "PREEMPTED",
            "NODE_FAIL",
            "DEADLINE",
            "BOOT_FAIL",
        }
        if (
            owner != user
            or ledger_account != account
            or not terminal
            or not directory.startswith("/")
            or "agent-safety-monitoring" in directory
            or name.startswith("asm-")
            or by_id[job].split("|")[-1].startswith("asm-")
            or receipt != {"job_name": name, "work_dir_sha256": digest(directory)}
        ):
            raise ValueError(
                "Excluded job is active, project-associated, or has mismatched metadata"
            )
        verified.add(job)
    if verified != set(ids):
        raise ValueError("An excluded job is missing from Slurm accounting")
    return "\n".join([rows[0], *(row for job, row in by_id.items() if job not in verified)])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument(
        "--identity", required=True, help="Study/split/shard or development trial identity"
    )
    parser.add_argument("--gpus", type=int, required=True)
    parser.add_argument("--minutes", type=int, required=True)
    parser.add_argument("--cap-hours", type=float, required=True)
    parser.add_argument("--since", default="2026-10-28")
    parser.add_argument("--prior-ledger", type=Path, action="append", default=[])
    parser.add_argument("--controller-self", action="store_true")
    parser.add_argument("--accounting-exclusions", type=Path)
    parser.add_argument("sbatch_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.sbatch_args
    if command and command[0] == "--":
        command = command[1:]
    if args.gpus < 1 or args.minutes < 1 or not command:
        parser.error("Positive resources and sbatch arguments/script required")
    # Explicit time/GPU overrides would defeat the cap check.
    if any(
        v.startswith(("--time", "--gpus", "--gres", "--array", "--nodes"))
        or v.startswith(("-t", "-N", "-a", "-G"))
        for v in command
    ):
        parser.error("Set resources through this wrapper; arrays/multi-node jobs are unsupported")
    user = getpass.getuser()
    account = next((v.split("=", 1)[1] for v in command if v.startswith("--account=")), None)
    token = "asm-" + digest(args.identity)[:24]
    with FileLock(args.ledger.with_suffix(".lock")):
        ledger = read_json(args.ledger) if args.ledger.exists() else {"submissions": []}
        previous_ledgers = [
            entry for p in args.prior_ledger for entry in read_json(p)["submissions"]
        ]
        known = ledger["submissions"] + previous_ledgers
        records = reconciled_accounting(
            lambda argv: subprocess.check_output(argv, text=True),
            known,
            user=user,
            since=args.since,
            account=account,
        )
        queued = subprocess.check_output(["squeue", "-u", user, "-h", "-o", "%i|%k"], text=True)
        if any(token in line for line in queued.splitlines()):
            raise SystemExit("Matching job is queued/running; reconcile it before retrying")
        previous = [r for r in known if r["identity"] == args.identity]
        previous_ids = {str(r["job_id"]) for r in previous if r.get("job_id")}
        matching = [
            line
            for line in records.splitlines()
            if token in line or line.split("|", 1)[0] in previous_ids
        ]
        if previous and previous[-1]["state"] == "submitting" and not matching:
            raise SystemExit("Ambiguous submission; reconcile Slurm before ledger repair")
        if previous_ids and not matching:
            raise SystemExit("Prior job missing from accounting; reconcile Slurm before retrying")
        if matching:
            states = [line.split("|")[1] for line in matching]
            if any(state.startswith("COMPLETED") for state in states):
                raise SystemExit(
                    "Completed allocation exists; inspect coverage before a new attempt"
                )
        exclusions = read_json(args.accounting_exclusions) if args.accounting_exclusions else {}
        scoped = exclude_unrelated_jobs(
            records,
            exclusions,
            known,
            lambda argv: subprocess.check_output(argv, text=True),
            user=user,
            account=account,
        )
        usage = allocation_usage(scoped)
        reserved = subprocess.check_output(
            ["squeue", "-u", user, "-h", "-o", "%i"], text=True
        ).strip()
        active = active_jobs(reserved, args.controller_self, os.environ)
        if active:
            raise SystemExit("Other jobs are active; reconcile reserved budget first")
        accounted_ids = {line.split("|", 1)[0] for line in records.splitlines()[1:]}
        missing_ids = {
            str(entry["job_id"]) for entry in known if entry.get("job_id")
        } - accounted_ids
        if missing_ids:
            raise SystemExit("Ledger allocations missing from accounting; reconcile before submit")
        if usage["allocated_gpu_hours"] + args.gpus * args.minutes / 60 > args.cap_hours:
            raise SystemExit("Requested allocation exceeds remaining approved total cap")
        entry = {
            "identity": args.identity,
            "token": token,
            "state": "submitting",
            "time": now(),
            "gpus": args.gpus,
            "minutes": args.minutes,
            "usage_before": usage,
            "nonproject_accounting_exclusions": exclusions,
            "command_hash": digest(command),
        }
        ledger["submissions"].append(entry)
        atomic_json(args.ledger, ledger)
        response = subprocess.check_output(
            [
                "sbatch",
                "--parsable",
                f"--comment={token}",
                f"--gpus={args.gpus}",
                f"--time={args.minutes}",
                *command,
            ],
            text=True,
        ).strip()
        entry.update(job_id=response.split(";")[0], state="submitted")
        atomic_json(args.ledger, ledger)
        print(json.dumps({"job_id": entry["job_id"], "identity": args.identity}))


if __name__ == "__main__":
    main()
