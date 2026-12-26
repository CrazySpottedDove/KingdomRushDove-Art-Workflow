#!/usr/bin/env bash
set -euo pipefail
cd "${DOVE_H3_HOME:-${XDG_CACHE_HOME:-$HOME/.cache}/kingdomrushdove-art/h3}"
mkdir -p input output logs jobs custom_nodes runtime/tmp runtime/cache
export TMPDIR=$PWD/runtime/tmp XDG_CACHE_HOME=$PWD/runtime/cache
export HF_HOME=$XDG_CACHE_HOME/hf HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export TRITON_CACHE_DIR=$XDG_CACHE_HOME/triton TORCH_HOME=$XDG_CACHE_HOME/torch
export CUDA_CACHE_PATH=$XDG_CACHE_HOME/cuda TORCHINDUCTOR_CACHE_DIR=$XDG_CACHE_HOME/torchinductor
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-8} OPENBLAS_NUM_THREADS=1
exec runtime/venv/bin/python -s -u runtime/ComfyUI/main.py --base-directory "$PWD" \
    --listen 127.0.0.1 --port "${H3_PORT:-8813}" --offline --disable-auto-launch \
    --disable-all-custom-nodes --disable-metadata --disable-assets --cache-none \
    --disable-pinned-memory --reserve-vram "${H3_RESERVE:-0.8}" --fast-disk
