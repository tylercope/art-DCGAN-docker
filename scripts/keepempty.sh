#!/bin/bash
# Keep only the newest N checkpoint pairs per experiment name.
# Epochs listed in MILESTONES are never removed.
#
# Usage (on the GPU host, second tmux pane or cron):
#   KEEP=3 bash /opt/art-DCGAN/keepempty.sh
#   KEEP=3 MILESTONES="100 200 400" bash scripts/keepempty.sh /workspace/checkpoints
#
# Default directory: /opt/art-DCGAN/checkpoints (often a symlink → /workspace/checkpoints)

set -euo pipefail
KEEP=${KEEP:-3}
MILESTONES=" ${MILESTONES:-} "
DIR=${1:-/opt/art-DCGAN/checkpoints}
cd "$DIR" || exit 1

prefixes=$(ls | sed -nE 's/_[0-9]+_net_G\.t7$//p' | sort -u)
for prefix in $prefixes; do
  # match <prefix>_<epoch> exactly, so "landscape" does not pick up "landscape_b_25"
  epochs=$(ls | sed -nE "s/^${prefix}_([0-9]+)_net_G\.t7$/\1/p" | sort -n)
  count=$(echo "$epochs" | wc -w | tr -d ' ')
  if [ "$count" -le "$KEEP" ]; then
    continue
  fi
  # drop oldest, keep newest KEEP
  drop=$(echo "$epochs" | head -n "$((count - KEEP))")
  for e in $drop; do
    case "$MILESTONES" in *" $e "*) continue ;; esac
    rm -f "${prefix}_${e}_net_G.t7" "${prefix}_${e}_net_D.t7"
    echo "removed ${prefix}_${e}"
  done
done
