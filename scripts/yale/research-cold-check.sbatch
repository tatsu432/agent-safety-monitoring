#!/usr/bin/env bash
#SBATCH --job-name=asm-research-cold-check
set -euo pipefail
umask 077
cd "${SLURM_SUBMIT_DIR:?}"
: "${ASM_CLIENT_PYTHON:?Use the staged research client}"
: "${ASM_STUDY_RUN:?Use the private control directory for this extension}"
job="${1:?Supply the exact GPU job ID}"
[[ "$job" =~ ^[0-9]+$ ]]
export PYTHONPATH="$PWD/src"
sacct -X -j "$job" -P -o JobID,State,ElapsedRaw,AllocTRES > "$ASM_STUDY_RUN/cold-${job}.sacct"
test -r "$ASM_OUTPUT/summary.json"
"$ASM_CLIENT_PYTHON" -m agent_safety_monitoring.cli analysis research-cold-accept \
    --cold "$ASM_OUTPUT" --runtime "$ASM_OUTPUT/jobs/$job/runtime.json" \
    --sacct "$ASM_STUDY_RUN/cold-${job}.sacct" --output "$ASM_STUDY_RUN/cold-accepted.json"
