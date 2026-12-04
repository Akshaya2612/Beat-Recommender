#!/usr/bin/env bash
# Push code changes to a running crawler and restart it. Progress is kept:
# on start it rebuilds its state from the previews already in storage.
set -euo pipefail
source "$(dirname "$0")/config.sh"

KEY=$(storage_key)
echo "Uploading crawler code..."
upload_crawler_code "$KEY"
az container restart -g "$RG" -n "$ACI_NAME" -o none
echo "Restarted. In ~2 minutes: bash crawler/azure/status.sh"
