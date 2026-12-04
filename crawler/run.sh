#!/usr/bin/env bash
# Container start command. Safe to rerun: each step skips work already done.
set -euo pipefail
WORK="${WORK_DIR:-/mnt/work}"
cd "$WORK"

# Keep a copy of all output on the file share, so crashes leave a readable log.
mkdir -p "$WORK/logs"
LOG="$WORK/logs/run-$(date +%Y%m%d-%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1

echo "installing packages..."
pip install -q --no-cache-dir --root-user-action=ignore polars httpx azure-storage-blob huggingface_hub

if [ ! -f tracks.parquet ]; then
  echo "selecting tracks (downloads ~9.5 GB once)..."
  python select_tracks.py --data-dir "$WORK/embeat_raw" --out tracks.parquet \
    --n "${N_TRACKS:-100000}" --min-year "${MIN_YEAR:-2021}"
  rm -rf "$WORK/embeat_raw"
fi

echo "starting crawl..."
python -u aci_run.py
echo "all done"
