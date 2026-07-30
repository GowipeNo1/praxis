#!/usr/bin/env bash
# ADR-0015 probe run — RISC Zero does not build on Windows, so this runs in WSL:
#   wsl -d Ubuntu -- bash /mnt/f/Desktop/praxis/tools/zkvm_probe/run_probe.sh [limit]
# Produces evals/zkvm_probe_result.json and evals/zkvm_receipt/.
set -euo pipefail
export PATH="$HOME/.risc0/bin:$HOME/.cargo/bin:/usr/local/bin:/usr/bin:/bin"
export RISC0_DEV_MODE=0   # a dev-mode receipt proves nothing; the eval asserts this
export PROBE_HOST="${PROBE_HOST:-$(uname -sr) $(nproc) cores}"
export PROBE_TOOLCHAIN="${PROBE_TOOLCHAIN:-$(rzup show 2>/dev/null | tr '\n' ' ' | sed 's/  */ /g')}"

here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
cd "$here/risc0"
cargo run --release -p host -- \
  "$repo/evals/zkvm_substring_batch.json" \
  "$repo/evals/zkvm_receipt" \
  "$repo/evals/zkvm_probe_result.json" \
  "${1:-1000000}"
