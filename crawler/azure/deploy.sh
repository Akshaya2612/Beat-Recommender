#!/usr/bin/env bash
# Upload the crawler to the file share and start it as a container job.
#   CONTACT=you@uw.edu bash crawler/azure/deploy.sh
# Optional: N_TRACKS (100000), MIN_YEAR (2021), MAX_YEAR, API_RATE (8, keep <= 10),
#   CPU (1) and MEMORY in GB (4): use CPU=2 MEMORY=16 when picking a balanced/unpopular batch
# Add a batch to an existing crawl (keeps everything already crawled):
#   APPEND_BATCH=2 MIN_YEAR=2000 MAX_YEAR=2020 CONTACT=you@uw.edu bash crawler/azure/deploy.sh
# Popularity-balanced sample (hits AND flops), for popularity prediction:
#   APPEND_BATCH=3 SAMPLE=balanced MIN_YEAR=2015 MAX_YEAR=2024 N_TRACKS=50000 CONTACT=... bash crawler/azure/deploy.sh
# Exact list of songs (e.g. ones with MIDI files), after uploading midi_ids.csv to the file share:
#   APPEND_BATCH=4 IDS_FILE=midi_ids.csv CONTACT=... bash crawler/azure/deploy.sh
# Only less popular songs (bottom 30% of their year), spread over years:
#   APPEND_BATCH=5 SAMPLE=unpopular MAX_PCT=0.3 MIN_YEAR=2000 MAX_YEAR=2024 N_TRACKS=30000 CONTACT=... bash crawler/azure/deploy.sh
set -euo pipefail
source "$(dirname "$0")/config.sh"
: "${CONTACT:?set CONTACT to your email, e.g. CONTACT=you@uw.edu bash crawler/azure/deploy.sh}"

KEY=$(storage_key)
CONN=$(storage_conn)
read -r -s -p "Hugging Face token (account must have accepted the Embeat dataset terms): " HF_TOKEN; echo

echo "Uploading crawler code to file share '$SHARE'..."
upload_crawler_code "$KEY"

echo "Starting container job '$ACI_NAME'..."
az container create -g "$RG" -n "$ACI_NAME" -l "$LOC" \
  --image "$IMAGE" --os-type Linux --cpu "${CPU:-1}" --memory "${MEMORY:-4}" \
  --restart-policy OnFailure \
  --azure-file-volume-account-name "$SA" --azure-file-volume-account-key "$KEY" \
  --azure-file-volume-share-name "$SHARE" --azure-file-volume-mount-path /mnt/work \
  --secure-environment-variables AZURE_STORAGE_CONNECTION_STRING="$CONN" HF_TOKEN="$HF_TOKEN" \
  --environment-variables AZURE_CONTAINER="$BLOB_CONTAINER" CONTACT="$CONTACT" \
      N_TRACKS="${N_TRACKS:-100000}" MIN_YEAR="${MIN_YEAR:-2021}" MAX_YEAR="${MAX_YEAR:-}" \
      APPEND_BATCH="${APPEND_BATCH:-}" SAMPLE="${SAMPLE:-top}" API_RATE="${API_RATE:-8}" \
      IDS_FILE="${IDS_FILE:-}" MAX_PCT="${MAX_PCT:-}" CDN_RATE="${CDN_RATE:-8}" \
  --command-line "bash /mnt/work/run.sh" -o none

echo "Started. Check progress with: bash crawler/azure/status.sh"
