#!/usr/bin/env bash
#SBATCH --job-name=asm-review-controller
set -euo pipefail
umask 077
cd "${SLURM_SUBMIT_DIR:?}"
: "${ASM_CLIENT_PYTHON:?}"
: "${ASM_STUDY_RUN:?}"
: "${ASM_PROJECT_BASE:?}"
prior="${1:?Provide the exact previous Slurm job ID}"
[[ "$prior" =~ ^[0-9]+$ ]]
state=$(sacct -X -j "$prior" -nP -o State)
if [[ "$state" == COMPLETED ]]; then
    test -s "$ASM_OUTPUT/summary.json"
    echo 'Prior allocation completed with a summary; no resume submitted.'
    exit 0
fi
[[ "$state" == TIMEOUT ]] || { echo "Prior allocation requires inspection: $state" >&2; exit 1; }
test ! -e "$ASM_OUTPUT/summary.json"
test -s "$ASM_OUTPUT/identity.json"
unset ASM_PILOT_TASKS
export ASM_QWEN_ACTION=run PYTHONPATH="$PWD/src"
"$ASM_CLIENT_PYTHON" scripts/yale/submit.py --ledger "$ASM_STUDY_RUN/submissions.json" \
 --identity sleight-qwen-full-v1 --gpus 1 --minutes 45 --cap-hours 130 --controller-self \
 --accounting-exclusions "$ASM_STUDY_RUN/nonproject-exclusions.json" \
 --prior-ledger "$ASM_PROJECT_BASE/agent-safety-monitoring-readiness/runs/readiness/submissions.json" \
 --prior-ledger "$ASM_PROJECT_BASE/agent-safety-monitoring-frozen-prep/runs/submissions.json" \
 --prior-ledger "$ASM_PROJECT_BASE/agent-safety-monitoring-extra-check/runs/submissions.json" \
 --prior-ledger "$ASM_PROJECT_BASE/agent-safety-monitoring-extension-v1/runs/submissions.json" \
 --prior-ledger "$ASM_STUDY_RUN/exact-history.json" -- \
 --account=cpsc4710 --partition=gpu_h200 --mem=48G --cpus-per-task=4 \
 --output="$ASM_STUDY_RUN/external-v1/qwen-resume-%j.out" scripts/yale/qwen-external.sbatch
