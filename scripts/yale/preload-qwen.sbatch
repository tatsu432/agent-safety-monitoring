#!/usr/bin/env bash
#SBATCH --job-name=asm-external-qwen-preload
set -euo pipefail
umask 077
: "${SLURM_JOB_ID:?}"
: "${ASM_RESEARCH_SCRATCH:?}"
export HF_HOME="$ASM_RESEARCH_SCRATCH/huggingface"
"${ASM_CLIENT_PYTHON:?}" - <<'PY'
from pathlib import Path
from huggingface_hub import snapshot_download

path = Path(snapshot_download(
    repo_id='Qwen/Qwen3-30B-A3B-Instruct-2507-FP8',
    revision='5a5a776300a41aaa681dd7ff0106608ef2bc90db', max_workers=2,
))
if not (path / 'config.json').is_file() or not any(p.is_file() for p in path.glob('*.safetensors')):
    raise RuntimeError('Pinned model snapshot is incomplete')
print('Pinned Qwen model snapshot is available')
PY
