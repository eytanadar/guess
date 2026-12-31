#!/bin/sh
# Builds web/public/kernel/ergm_kernel.wasm from py/guess/kernel/ergm_kernel.c, latent_kernel.c, paths_kernel.c, stats_kernel.c, openord_kernel.c and fa2g_kernel.c (commit the result:
# web builds then need no toolchain). Needs clang with the wasm32 target and lld's wasm-ld
# (macOS: brew install lld). CPython builds its own shared library on first use (guess/ergmkernel.py).
set -e
cd "$(dirname "$0")/../.."
LD=$(command -v wasm-ld || echo /opt/homebrew/bin/wasm-ld)
clang --target=wasm32 -O2 -nostdlib -fuse-ld="$LD" -Wl,--no-entry -Wl,--export-dynamic \
  -o web/public/kernel/ergm_kernel.wasm py/guess/kernel/ergm_kernel.c py/guess/kernel/latent_kernel.c \
  py/guess/kernel/paths_kernel.c py/guess/kernel/stats_kernel.c py/guess/kernel/openord_kernel.c \
  py/guess/kernel/fa2g_kernel.c
echo "web/public/kernel/ergm_kernel.wasm: $(wc -c < web/public/kernel/ergm_kernel.wasm) bytes"
