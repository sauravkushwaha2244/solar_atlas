#!/usr/bin/env bash
# Optional local generation for x86-64 Linux. Run in a separate terminal.
set -eu
dest="${XDG_CACHE_HOME:-$HOME/.cache}/surya-atlas-model"
mkdir -p "$dest"
cd "$dest"
if ! test -f build/bin/llama-server; then
 curl -fL --retry 2 https://github.com/ggml-org/llama.cpp/releases/download/b6000/llama-b6000-bin-ubuntu-x64.zip -o llama.zip
 echo '66244356dd242ae3a2510929ec4a840db65a3f9e7ad712918dbf02a266badfa5  llama.zip' | sha256sum -c
 unzip -oq llama.zip
fi
url="${SOLAR_GGUF_URL:-https://huggingface.co/maddyy2222/qwen-solar-app/resolve/a3a130f3f33a4cc27a70a596ef1d840eceb9b363/surya-4b-Q4_K_M.gguf}"
sha="${SOLAR_GGUF_SHA256:-265f01a6eb68d34ea2ea4c3493e6e522b0a0151d1628d427b9274ff6d03742d7}"
[[ "$sha" =~ ^[a-fA-F0-9]{64}$ ]] || exit 2
model="$sha.gguf"
# A manually installed GGUF can share the legacy filename with the old baseline.
if [[ -f model.gguf && -z "${SOLAR_GGUF_URL:-}" && -z "${SOLAR_GGUF_SHA256:-}" ]]; then
    legacy_sha=$(sha256sum model.gguf)
    if [[ "${legacy_sha%% *}" != 6eb923e7d26e9cea28811e1a8e852009b21242fb157b26149d3b188f3a8c8653 ]]; then
        model=model.gguf
    fi
fi
if [[ ! -f "$model" ]]; then
    partial=$(mktemp ./partial.XXXXXXXX)
    trap 'rm -f "$partial"' EXIT
    curl -fL --retry 2 "$url" -o "$partial"
    echo "$sha  $partial" | sha256sum -c
    mv "$partial" "$model"
elif [[ "$model" != model.gguf ]]; then
    echo "$sha  $model" | sha256sum -c
fi
exec build/bin/llama-server -m "$model" --host 127.0.0.1 --port 8091 -t 3 -c 4096
