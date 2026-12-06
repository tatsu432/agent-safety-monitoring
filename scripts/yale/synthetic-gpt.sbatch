#!/usr/bin/env bash
#SBATCH --job-name=asm-synthetic-gpt
set -euo pipefail
umask 077
cd "${SLURM_SUBMIT_DIR:?}"
: "${ASM_CLIENT_PYTHON:?}"
: "${ASM_IMAGE:?}"
: "${ASM_OUTPUT:?}"
[[ "${SLURM_GPUS_ON_NODE:?}" == 1 ]]
[[ $(nvidia-smi --query-gpu=name --format=csv,noheader) == 'NVIDIA H200' ]]
[[ $(apptainer exec --cleanenv "$ASM_IMAGE" python3 -c 'import vllm; print(vllm.__version__)') == 0.11.0 ]]
export HF_HUB_OFFLINE=1 PYTHONPATH="$PWD/src"
job="$ASM_OUTPUT/jobs/$SLURM_JOB_ID"
mkdir -p "$job"
bash scripts/yale/serve.sh > "$job/server.log" 2>&1 &
server=$!
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 5 > "$job/gpu-memory.csv" &
telemetry=$!
trap 'kill -TERM "$server" "$telemetry" 2>/dev/null || true' EXIT
ready=0
for ((i=0; i<180; i++)); do
    kill -0 "$server" 2>/dev/null || exit 1
    if curl --fail --silent http://127.0.0.1:8000/health >/dev/null; then ready=1; break; fi
    sleep 5
done
[[ "$ready" == 1 ]]
args=(run --protocol "${ASM_SYNTH_PROTOCOL:?}" --output "$ASM_OUTPUT")
if [[ -n "${ASM_SYNTH_PILOT:-}" ]]; then args+=(--max-scenarios "$ASM_SYNTH_PILOT"); fi
"$ASM_CLIENT_PYTHON" scripts/analysis/synthetic_authorization.py "${args[@]}"
