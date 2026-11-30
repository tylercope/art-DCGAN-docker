#!/usr/bin/env bash
# Run the huggan/wikiart genre exporter using the image-baked conda env.
# Usage:
#   /opt/bin/export-genre.sh --genre landscape --output-dir /workspace/data/landscape
set -euo pipefail

# shellcheck source=/dev/null
source /opt/miniconda/etc/profile.d/conda.sh
conda activate wikiart

exec python /opt/bin/export_huggan_wikiart_genre.py "$@"
