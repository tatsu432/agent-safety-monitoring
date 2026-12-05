#!/usr/bin/env bash
#SBATCH --job-name=asm-research-preload
set -euo pipefail
umask 077
cd "${SLURM_SUBMIT_DIR:?}"
: "${SLURM_JOB_ID:?Run on a CPU compute node}"
: "${ASM_RESEARCH_SCRATCH:?Use the extension project-owned scratch directory}"
export HF_HOME="$ASM_RESEARCH_SCRATCH/huggingface"
export UV_CACHE_DIR="$ASM_RESEARCH_SCRATCH/uv-cache"
export UV_PROJECT_ENVIRONMENT="$ASM_RESEARCH_SCRATCH/client"
mkdir -p "$HF_HOME" "$UV_CACHE_DIR"
lock="$ASM_RESEARCH_SCRATCH/preload.lock"
exec 9>"$lock"
flock -n 9
uv sync --locked --python 3.12.15 --extra tokenizer --extra tracking
"$UV_PROJECT_ENVIRONMENT/bin/python" - <<'PY'
from pathlib import Path

from huggingface_hub import snapshot_download

snapshot = Path(snapshot_download(
    repo_id="openai/gpt-oss-20b",
    revision="6cee5e81ee83917806bbde320786a8fb61efebee",
    ignore_patterns=["metal/*", "original/*"],
    max_workers=2,
))
required = ["config.json", "tokenizer.json", "model.safetensors.index.json"]
if any(not (snapshot / path).is_file() for path in required) or not any(
    path.is_file() for path in snapshot.glob("model-*.safetensors")
):
    raise RuntimeError("Pinned model snapshot is incomplete")
print("Pinned project runtime and model are available")
PY
