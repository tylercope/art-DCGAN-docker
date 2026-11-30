#!/usr/bin/env bash
# Summarise an art-DCGAN training log: seed, stalled updates, seconds per epoch,
# then mean Err_G / Err_D every EVERY epochs (default 5).
# Usage: log-summary.sh LOGFILE [EVERY]
set -euo pipefail
LOG=${1:?usage: log-summary.sh LOGFILE [EVERY]}
EVERY=${2:-5}

grep -m1 'Random Seed' "$LOG" || true
awk -v every="$EVERY" '
  /Err_G:/ {
    e = $2; gsub(/[^0-9]/, "", e); e += 0
    for (i = 1; i <= NF; i++) { if ($i == "Err_G:") g = $(i+1); if ($i == "Err_D:") d = $(i+1) }
    G[e] += g; D[e] += d; N[e]++; updates++
    if (g + 0 > 27.6) stalled++
    if (e > last) last = e
  }
  /End of epoch/ { secs += $NF; epochs++ }
  END {
    printf "updates: %d   stalled (Err_G 27.63): %d\n", updates, stalled
    if (epochs) printf "epochs finished: %d   mean %.0f s/epoch\n", epochs, secs / epochs
    for (e = every; e <= last; e += every)
      if (e in N) printf "epoch %4d   Err_G %6.2f   Err_D %5.2f\n", e, G[e] / N[e], D[e] / N[e]
  }' "$LOG"
