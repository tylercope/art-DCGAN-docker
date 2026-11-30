#!/bin/bash
# Keep only the newest N checkpoint pairs per experiment name.
# Barrat-style disk hygiene for long niter runs (saveIter=25 → many .t7 files).
#
# Usage (on the GPU host, second tmux pane or cron):
#   KEEP=3 bash /opt/art-DCGAN/keepempty.sh
#   # or:
#   KEEP=3 bash scripts/keepempty.sh /workspace/checkpoints
#
# Default directory: /opt/art-DCGAN/checkpoints (often a symlink → /workspace/checkpoints)

set -euo pipefail
KEEP=${KEEP:-3}
DIR=${1:-/opt/art-DCGAN/checkpoints}
cd "$DIR" || exit 1

shopt -s nullglob
for g in *_net_G.t7; do
  :
done

prefixes=$(ls *_net_G.t7 2>/dev/null | sed -E 's/_[0-9]+_net_G\.t7$//' | sort -u || true)
for prefix in $prefixes; do
  epochs=$(ls ${prefix}_*_net_G.t7 2>/dev/null | sed -E 's/.*_([0-9]+)_net_G\.t7$/\1/' | sort -n)
  count=$(echo "$epochs" | wc -w | tr -d ' ')
  if [ "$count" -le "$KEEP" ]; then
    continue
  fi
  # drop oldest, keep newest KEEP
  drop=$(echo "$epochs" | head -n "$((count - KEEP))")
  for e in $drop; do
    rm -f "${prefix}_${e}_net_G.t7" "${prefix}_${e}_net_D.t7"
    echo "removed ${prefix}_${e}"
  done
done
