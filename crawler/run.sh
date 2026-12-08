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
pip install -q --no-cache-dir --root-user-action=ignore polars numpy httpx azure-storage-blob huggingface_hub

YEARS=(--min-year "${MIN_YEAR:-2021}" --sample "${SAMPLE:-top}")
[ -n "${MAX_YEAR:-}" ] && YEARS+=(--max-year "$MAX_YEAR")
# IDS_FILE: a csv/parquet with a track_id column, uploaded to the file share (e.g. MIDI-linked songs)
[ -n "${IDS_FILE:-}" ] && YEARS+=(--ids "$WORK/$IDS_FILE")
# MAX_PCT: with SAMPLE=unpopular, the highest within-year popularity percentile to take (default 0.3)
[ -n "${MAX_PCT:-}" ] && YEARS+=(--max-pct "$MAX_PCT")

if [ ! -f tracks.parquet ]; then
  echo "selecting tracks (downloads ~9.5 GB once)..."
  python -u select_tracks.py --data-dir "$WORK/embeat_raw" --out tracks.parquet \
    --n "${N_TRACKS:-100000}" "${YEARS[@]}"
  rm -rf "$WORK/embeat_raw"
elif [ -n "${APPEND_BATCH:-}" ] && [ ! -f ".batch-${APPEND_BATCH}.selected" ]; then
  echo "adding batch ${APPEND_BATCH} to tracks.parquet (downloads ~9.5 GB once)..."
  cp tracks.parquet "tracks.before-batch-${APPEND_BATCH}.parquet"
  python -u select_tracks.py --data-dir "$WORK/embeat_raw" --append tracks.parquet \
    --batch "$APPEND_BATCH" --out tracks.parquet --n "${N_TRACKS:-100000}" "${YEARS[@]}"
  touch ".batch-${APPEND_BATCH}.selected"
  rm -rf "$WORK/embeat_raw"
elif [ -n "${APPEND_BATCH:-}" ]; then
  echo "NOTE: batch ${APPEND_BATCH} was already selected earlier, so no new songs are picked."
  echo "      To add songs, deploy again with a new APPEND_BATCH number."
fi

echo "starting crawl..."
python -u aci_run.py
echo "all done"
