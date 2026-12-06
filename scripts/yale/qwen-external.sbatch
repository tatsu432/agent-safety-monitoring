#!/usr/bin/env bash
#SBATCH --job-name=asm-qwen-external
set -euo pipefail
umask 077
cd "${SLURM_SUBMIT_DIR:?}"
: "${ASM_CLIENT_PYTHON:?}"
: "${ASM_IMAGE:?}"
: "${ASM_OUTPUT:?}"
: "${ASM_IMAGE_SHA256:?}"
[[ "${SLURM_GPUS_ON_NODE:?}" == 1 ]]
[[ $(nvidia-smi --query-gpu=name --format=csv,noheader) == 'NVIDIA H200' ]]
[[ $(apptainer exec --cleanenv "$ASM_IMAGE" python3 -c 'import vllm; print(vllm.__version__)') == 0.11.0 ]]
[[ $(sha256sum "$ASM_IMAGE" | cut -d' ' -f1) == "$ASM_IMAGE_SHA256" ]]
export HF_HUB_OFFLINE=1 PYTHONPATH="$PWD/src"
job="$ASM_OUTPUT/jobs/$SLURM_JOB_ID"
mkdir -p "$job"
apptainer exec --nv --cleanenv --bind "${HF_HOME:?}:$HF_HOME" \
  --env "HF_HOME=$HF_HOME" --env "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:?}" \
  "$ASM_IMAGE" python3 -m vllm.entrypoints.openai.api_server \
  --model Qwen/Qwen3-30B-A3B-Instruct-2507-FP8 \
  --revision 5a5a776300a41aaa681dd7ff0106608ef2bc90db \
  --tokenizer-revision 5a5a776300a41aaa681dd7ff0106608ef2bc90db \
  --disable-log-requests --no-enable-prefix-caching --host 127.0.0.1 --port 8000 \
  --tensor-parallel-size 1 --max-model-len 131072 --max-num-seqs 1 > "$job/server.log" 2>&1 &
server=$!
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -l 5 > "$job/gpu-memory.csv" &
telemetry=$!
trap 'kill -TERM "$server" "$telemetry" 2>/dev/null || true' EXIT
ready=0
for ((i=0; i<180; i++)); do
    kill -0 "$server" 2>/dev/null || { echo 'Qwen server exited' >&2; exit 1; }
    if curl --fail --silent http://127.0.0.1:8000/health >/dev/null; then ready=1; break; fi
    sleep 5
done
[[ "$ready" == 1 ]]
case "${ASM_QWEN_ACTION:?}" in
  smoke) "$ASM_CLIENT_PYTHON" scripts/analysis/qwen_smoke.py --config configs/model/qwen3-30b-a3b-fp8.json --output "$ASM_OUTPUT" ;;
  run)
    args=(run --data "${ASM_DATA:?}" --original-freeze "${ASM_FREEZE:?}"
      --cohort "${ASM_COHORT:?}" --protocol "${ASM_PROTOCOL:?}" --output "$ASM_OUTPUT")
    if [[ -n "${ASM_PILOT_TASKS:-}" ]]; then args+=(--max-tasks "$ASM_PILOT_TASKS"); fi
    "$ASM_CLIENT_PYTHON" scripts/analysis/external_baseline.py "${args[@]}"
    ;;
  *) exit 2 ;;
esac
