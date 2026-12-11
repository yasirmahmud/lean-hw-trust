#!/usr/bin/env bash
export PATH="$HOME/.elan/bin:$PATH"
export LEAN_NUM_THREADS=4
export ZSTD_NBTHREADS=4
for toolchain in leanprover/lean4:v4.34.1 leanprover/lean4:v4.36.0 leanprover/lean4:v4.32.1 leanprover/lean4:v4.35.0 leanprover/lean4:v4.24.0 leanprover/lean4:v4.29.0; do
  echo "[$(date -u +%FT%TZ)] elan toolchain install $toolchain"
  elan toolchain install "$toolchain"
  echo "exit=$?"
done
