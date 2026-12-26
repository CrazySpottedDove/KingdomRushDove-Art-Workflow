#!/usr/bin/env bash
# Arch WSL, Python 3.12, x86-64, NVIDIA. Model files live outside this checkout.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cache=${DOVE_H3_HOME:-${XDG_CACHE_HOME:-$HOME/.cache}/kingdomrushdove-art/h3}
case "${1:-help}" in
    help|--help)
        echo "Usage: bash scripts/setup.sh hf|modelscope|check|urls"
        echo "Read https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE before downloading."
        exit ;;
    urls)
        while read -r hash file; do
            echo "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/7361244d1a5a44bb6d1b3e72b9b2fe3d7bba968e/${file#models/}"
        done <"$here/../doveart/models.sha256"
        exit ;;
    hf) url=https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/7361244d1a5a44bb6d1b3e72b9b2fe3d7bba968e ;;
    modelscope) url=https://www.modelscope.cn/models/Comfy-Org/MiniMax-H3/resolve/master ;;
    check)
        cd "$cache"
        runtime/venv/bin/python -m pip check
        test -f runtime/ComfyUI/main.py
        exec sha256sum -c "$here/../doveart/models.sha256" ;;
    *) echo "Usage: bash setup.sh [hf|modelscope|check]" >&2; exit 2 ;;
esac
echo "Local H3 model license and use restrictions: https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/main/LICENSE"
mkdir -p "$cache"
cd "$cache"
mkdir -p runtime/{tmp,pip-cache} input output logs jobs custom_nodes
export TMPDIR=$PWD/runtime/tmp PIP_CACHE_DIR=$PWD/runtime/pip-cache
rev=908b255d84823bcd8449ce149bdd1ef3706a6490
tarball=runtime/comfy.tar.gz
if [[ ! -e "$tarball" ]]; then
    curl --fail --location --retry 5 -C - -o "$tarball.part" "https://codeload.github.com/Comfy-Org/ComfyUI/tar.gz/$rev"
    mv "$tarball.part" "$tarball"
fi
echo "507d038bd0de57d6a3c57c13f391ef7e4c5fbfb4aaa0aa28f1cf8c5d490bfe98  $tarball" | sha256sum -c -
if [[ ! -d runtime/ComfyUI ]]; then
    unpack=$(mktemp -d runtime/unpack.XXXXXX)
    tar -xzf "$tarball" --strip-components=1 -C "$unpack"
    mv "$unpack" runtime/ComfyUI
fi
test -x runtime/venv/bin/python || python3.12 -m venv runtime/venv
py=runtime/venv/bin/python
if [[ -e wheels.sha256 ]] && sha256sum --quiet -c wheels.sha256; then
    "$py" -m pip install --disable-pip-version-check --no-index runtime/wheels/*.whl
else
    "$py" -m pip install --disable-pip-version-check --only-binary=:all: --retries 5 --timeout 180 -r "$here/comfy-linux-cu130.lock"
fi
"$py" -m pip check
"$py" -c 'import torch,torchvision; print(torch.__version__,torchvision.__version__,torch.version.cuda,torch.cuda.get_device_name());print(torch.ones(1,device="cuda"))'
while read -r hash name; do
    mkdir -p "${name%/*}"
    printf '%s/%s\n  dir=%s\n  out=%s\n  checksum=sha-256=%s\n' \
        "$url" "${name#models/}" "${name%/*}" "${name##*/}" "$hash"
done <"$here/../doveart/models.sha256" >download.list
aria2c -x 4 -s 4 -j 2 -c --min-split-size=16M --file-allocation=none \
    --auto-file-renaming=false --check-integrity=true --max-tries=6 --retry-wait=5 \
    --connect-timeout=22 --timeout=90 --input-file=download.list
sha256sum -c "$here/../doveart/models.sha256"
