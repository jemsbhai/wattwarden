#!/usr/bin/env bash
# EXP-006: x86 replication of the bench/served thread-scaling divergence.
# Pre-registered protocol: LOGBOOK.md, EXP-006.
# Run from the root of a wattwarden clone on the x86 host:
#   bash scripts/exp006_x86_replication.sh
# Mirrors EXP-001/EXP-002: llama.cpp commit 6fed9f6ff, same GGUF files,
# llama-bench Q4_0 at threads {1,2,4,8,16} (5 reps, JSON), then the
# wattwarden sweep with configs/exp006_x86.yaml.
set -euo pipefail

LLAMA_SHA="6fed9f6ff"
BASE="${HOME}/wwbench"
MODELS="${BASE}/models"
HF="https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main"
REPO_ROOT="$(pwd)"
OUT="${REPO_ROOT}/experiments/exp_006_x86_replication"
THREADS_SET=(1 2 4 8 16)
REPS=5

mkdir -p "${BASE}" "${MODELS}" "${OUT}"

echo "== environment =="
{
  echo "captured_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "uname: $(uname -a)"
  echo "gcc: $(gcc --version | head -1)"
  echo "cmake: $(cmake --version | head -1)"
  echo "nproc: $(nproc)"
  echo "-- lscpu --"
  lscpu
} > "${OUT}/environment.txt"
cat "${OUT}/environment.txt"

echo "== llama.cpp at ${LLAMA_SHA} =="
cd "${BASE}"
if [ ! -d llama.cpp ]; then
  git clone https://github.com/ggml-org/llama.cpp
fi
cd llama.cpp
git fetch --quiet origin
git checkout --quiet "${LLAMA_SHA}"
echo "checked out: $(git rev-parse HEAD)"
if [ ! -x build-generic/bin/llama-bench ]; then
  cmake -B build-generic -DCMAKE_BUILD_TYPE=Release
  cmake --build build-generic -j"$(nproc)" --target llama-server llama-bench
fi
BENCH="${BASE}/llama.cpp/build-generic/bin/llama-bench"
SERVER="${BASE}/llama.cpp/build-generic/bin/llama-server"

echo "== models =="
cd "${MODELS}"
for f in qwen2.5-1.5b-instruct-q4_0.gguf \
         qwen2.5-1.5b-instruct-q4_k_m.gguf \
         qwen2.5-1.5b-instruct-q8_0.gguf; do
  if [ ! -f "$f" ]; then
    echo "downloading $f"
    curl -fL -o "$f" "${HF}/$f"
  fi
done
# The sweep config resolves model paths relative to the repo root.
ln -sfn "${MODELS}" "${REPO_ROOT}/models"

echo "== llama-bench, Q4_0 =="
MODEL="${MODELS}/qwen2.5-1.5b-instruct-q4_0.gguf"
mkdir -p "${OUT}/bench"
for threads in "${THREADS_SET[@]}"; do
  if [ "${threads}" -gt "$(nproc)" ]; then
    echo "skipping t=${threads}: above nproc=$(nproc)"
    continue
  fi
  for rep in $(seq 1 "${REPS}"); do
    echo "== bench t=${threads} rep=${rep}/${REPS} =="
    "${BENCH}" -m "${MODEL}" -t "${threads}" -p 512 -n 128 -o json \
      > "${OUT}/bench/generic_t${threads}_rep${rep}.json"
  done
done

echo "== wattwarden sweep =="
cd "${REPO_ROOT}"
if [ ! -d .venv-exp006 ]; then
  python3 -m venv .venv-exp006
fi
.venv-exp006/bin/pip install --quiet -e .
cp configs/exp006_x86.yaml "${OUT}/exp006_x86_frozen.yaml"
.venv-exp006/bin/wattwarden sweep \
  --config configs/exp006_x86.yaml \
  --exp-id exp_006_x86_replication \
  --server-bin "${SERVER}" \
  --repo-root "${REPO_ROOT}"

echo "EXP-006 RUN COMPLETE. Raw files under ${OUT} and experiments/."
echo "Pack for transfer:"
echo "  tar czf ~/exp006_raw.tgz -C ${REPO_ROOT} experiments/exp_006_x86_replication"
