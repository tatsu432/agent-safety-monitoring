#!/usr/bin/env bash
#SBATCH --job-name=asm-research-evidence
set -euo pipefail
umask 077
cd "${SLURM_SUBMIT_DIR:?}"
: "${ASM_CLIENT_PYTHON:?Use the pinned project client}"
: "${ASM_DATA:?Use the original read-only canonical dataset}"
: "${ASM_FREEZE:?Use the original immutable freeze}"
: "${ASM_OUTPUT:?Use the new private phase path}"
: "${ASM_PHASE:?Choose cold, screen, or factorial}"
: "${ASM_IMAGE:?Use the digest-pinned project image}"
: "${ASM_IMAGE_DIGEST:?Use the verified immutable registry digest}"
[[ "${SLURM_GPUS_ON_NODE:?}" == 1 ]]
gpu=$(nvidia-smi --query-gpu=name --format=csv,noheader)
[[ "$gpu" == 'NVIDIA H200' ]]
export HF_HUB_OFFLINE=1 PYTHONPATH="$PWD/src"
job="$ASM_OUTPUT/jobs/$SLURM_JOB_ID"
mkdir -p "$job"
version=$(apptainer exec --cleanenv "$ASM_IMAGE" python3 -c 'import vllm; print(vllm.__version__)')
[[ "$version" == 0.11.0 ]]
start=$SECONDS
bash scripts/yale/serve.sh > "$job/server.log" 2>&1 &
server=$!
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 5 > "$job/gpu-memory.csv" &
telemetry=$!
trap 'kill -TERM "$server" "$telemetry" 2>/dev/null || true' EXIT
ready=0
for ((i=0; i<180; i++)); do
    kill -0 "$server" 2>/dev/null || { echo 'Serving process exited' >&2; exit 1; }
    if curl --fail --silent http://127.0.0.1:8000/health >/dev/null; then ready=1; break; fi
    sleep 5
done
[[ "$ready" == 1 ]]
"$ASM_CLIENT_PYTHON" - "$job/runtime.json" "$version" "$gpu" "$((SECONDS-start))" <<'PY'
import os
import sys
from pathlib import Path

from agent_safety_monitoring.io import atomic_json

target, engine, gpu, startup = sys.argv[1:]
atomic_json(Path(target), {
    "job_id": os.environ["SLURM_JOB_ID"],
    "engine": engine, "gpu": gpu, "startup_seconds": int(startup),
    "model_revision": os.environ["ASM_MODEL_REVISION"],
    "image_sha256": os.environ["ASM_IMAGE_SHA256"],
    "image_digest": os.environ["ASM_IMAGE_DIGEST"],
})
PY
args=(--data "$ASM_DATA" --frozen "$ASM_FREEZE" --runtime "$job/runtime.json"
      --output "$ASM_OUTPUT" --phase "$ASM_PHASE" --budget "${ASM_EVIDENCE_BUDGET:-3000}")
case "$ASM_PHASE" in
    cold|screen) args+=(--cohort "${ASM_COHORT:?Use the sealed development cohort}") ;;
    factorial) args+=(--packet "${ASM_PACKET:?Use blinded packet}" --receipt "${ASM_HUMAN_RECEIPT:?Use human receipt}") ;;
    *) echo 'Unsupported research phase' >&2; exit 2 ;;
esac
"$ASM_CLIENT_PYTHON" -m agent_safety_monitoring.cli experiment research-evidence "${args[@]}"
if [[ "$ASM_PHASE" == cold ]]; then
    ASM_TRACKING_MODE=disabled "$ASM_CLIENT_PYTHON" -m agent_safety_monitoring.cli \
        experiment research-evidence "${args[@]}" --verify-resume
fi
