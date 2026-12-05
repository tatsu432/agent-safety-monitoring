#!/usr/bin/env bash
#SBATCH --job-name=asm-review-controller
set -euo pipefail
umask 077
cd "${SLURM_SUBMIT_DIR:?}"
: "${ASM_CLIENT_PYTHON:?Use the staged research client}"
: "${ASM_PROJECT_BASE:?Use the authorized course account project path}"
: "${ASM_STUDY_RUN:?Use the private control directory for this extension}"
: "${ASM_COHORT:?Use the sealed research development cohort}"
: "${ASM_PREFLIGHT:?Use the selected software-only tokenizer audit}"
: "${ASM_ACCOUNTING_EXCLUSIONS:?Use exact non-project allocation receipts}"
: "${ASM_EVIDENCE_BUDGET:?Set the budget selected on development input coverage}"
export PYTHONPATH="$PWD/src"
export ASM_PHASE=cold
export ASM_OUTPUT="$ASM_STUDY_RUN/cold"
mkdir -p "$ASM_STUDY_RUN/logs"
"$ASM_CLIENT_PYTHON" - "$ASM_COHORT" "$ASM_PREFLIGHT" "$ASM_EVIDENCE_BUDGET" <<'PY'
import sys
from pathlib import Path

from agent_safety_monitoring.experiments.research_evidence import verified_file
from agent_safety_monitoring.io import read_json

cohort_path, preflight_path, budget = sys.argv[1:]
cohort = verified_file(Path(cohort_path))
audit = read_json(Path(preflight_path))
if (
    audit["cohort_hash"] != cohort["hash"] or audit["cap_added_prompt_tokens"] != int(budget)
    or audit["status"] != "real_tokenizer_software_only" or audit["matched_cases"] <= 4
):
    raise ValueError("Cold launch requires a matching majority-coverage preflight")
PY
reply=$("$ASM_CLIENT_PYTHON" scripts/yale/submit.py \
    --ledger "$ASM_STUDY_RUN/submissions.json" \
    --identity "evidence-v2-cold-$ASM_EVIDENCE_BUDGET" --gpus 1 --minutes 90 --cap-hours 130 \
    --accounting-exclusions "$ASM_ACCOUNTING_EXCLUSIONS" --controller-self \
    --prior-ledger "$ASM_PROJECT_BASE/agent-safety-monitoring-readiness/runs/readiness/submissions.json" \
    --prior-ledger "$ASM_PROJECT_BASE/agent-safety-monitoring-frozen-prep/runs/submissions.json" \
    --prior-ledger "$ASM_PROJECT_BASE/agent-safety-monitoring-extra-check/runs/submissions.json" \
    --prior-ledger "$ASM_PROJECT_BASE/agent-safety-monitoring-extension-v1/runs/submissions.json" \
    --prior-ledger "$ASM_STUDY_RUN/exact-history.json" -- \
    --account=cpsc4710 --partition=gpu_h200 --mem=48G --cpus-per-task=4 \
    --output="$ASM_STUDY_RUN/logs/cold-%j.out" scripts/yale/research-evidence.sbatch)
printf '%s\n' "$reply"
job=$("$ASM_CLIENT_PYTHON" -c 'import json,sys; print(json.load(sys.stdin)["job_id"])' <<<"$reply")
sbatch --parsable --account=cpsc4710 --partition=day --time=00:05:00 --mem=2G \
    --dependency="afterany:$job" --output="$ASM_STUDY_RUN/logs/cold-check-%j.out" \
    scripts/yale/research-cold-check.sbatch "$job"
