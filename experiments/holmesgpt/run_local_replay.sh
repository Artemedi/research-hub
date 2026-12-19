#!/usr/bin/env bash
# Usage: run_local_replay.sh RUNTIME_DIR MODEL CASES OUTPUT SEED [CASE_ID]
set -euo pipefail

if (( $# < 5 || $# > 6 )); then
  echo "Usage: $0 RUNTIME_DIR qwen2.5-3b|qwen2.5-7b|qwen3.5-9b CASES OUTPUT SEED [CASE_ID]" >&2
  exit 2
fi
runtime="$(realpath "$1")"
model="$2"
cases="$(realpath "$3")"
output="$(realpath -m "$4")"
seed="$5"
runner="$(cd "$(dirname "$0")" && pwd)/cloud_replay.py"
port=18080
umask 077
server_args=()
case "$model" in
  qwen2.5-3b)
    weights="$runtime/models/qwen2.5-3b-instruct-q4_k_m.gguf"
    hashes=(626b4a6678b86442240e33df819e00132d3ba7dddfe1cdc4fbb18e0a9615c62d)
    files=("$weights")
    ;;
  qwen2.5-7b)
    weights="$runtime/models/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf"
    hashes=(dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db
            539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a)
    files=("$weights" "$runtime/models/qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf")
    ;;
  qwen3.5-9b)
    weights="$runtime/models/Qwen3.5-9B-Q6_K.gguf"
    hashes=(91898433cf5ce0a8f45516a4cc3e9343b6e01d052d01f684309098c66a326c59)
    files=("$weights")
    server_args=(--reasoning off --chat-template-kwargs '{"enable_thinking":false}')
    ;;
  *) echo "Unsupported model: $model" >&2; exit 2 ;;
esac
extra=(--arm "${REPLAY_ARM:-holmes}")
for i in "${!files[@]}"; do
  printf '%s  %s\n' "${hashes[i]}" "${files[i]}" | sha256sum -c
  extra+=(--weight-sha256 "${hashes[i]}")
done
test ! -e "$output"
test ! -e "$output.events"
test ! -e "$output.server.log"
"$runtime/llama-b13468/llama-server" -m "$weights" --alias "$model" \
  --host 127.0.0.1 --port "$port" --api-key local-replay \
  -c 4096 -t 8 -tb 8 -np 1 --jinja -ngl 0 "${server_args[@]}" > "$output.server.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true' EXIT
for ((i=0;i<60;i++)); do
  if curl --max-time 2 --noproxy '*' -fsS "http://127.0.0.1:$port/health" >/dev/null 2>&1; then
    break
  fi
  kill -0 "$server" 2>/dev/null || exit 1
  sleep 1
done
curl --max-time 2 --noproxy '*' -fsS "http://127.0.0.1:$port/health" >/dev/null
kill -0 "$server"
if (( $# == 6 )); then extra+=(--case-id "$6"); fi
env -i HOME="$HOME" PATH="$PATH" LANG=C.UTF-8 "$runtime/.venv/bin/python" "$runner" \
  --server-pid "$server" --cases "$cases" --model "$model" --seed "$seed" --port "$port" --output "$output" "${extra[@]}"
