#!/usr/bin/env bash
# Container state, the key lines of the latest crawler log, and whether the
# crawl has finished (manifest.parquet exists).
set -euo pipefail
source "$(dirname "$0")/config.sh"
KEY=$(storage_key)

echo "== Container"
az container show -g "$RG" -n "$ACI_NAME" --query "{state:instanceView.state, restarts:containers[0].instanceView.restartCount, now:containers[0].instanceView.currentState.state, lastExit:containers[0].instanceView.previousState.exitCode}" -o table

echo
echo "== Latest log (saved on the file share, survives crashes)"
LATEST=$(az storage file list --account-name "$SA" --account-key "$KEY" --share-name "$SHARE" \
           --path logs --query "sort_by(@, &name)[-1].name" -o tsv 2>/dev/null || true)
if [ -n "$LATEST" ]; then
  TMP=$(mktemp)
  az storage file download --account-name "$SA" --account-key "$KEY" --share-name "$SHARE" \
    --path "logs/$LATEST" --dest "$TMP" -o none
  echo "($LATEST)"
  grep -E "found|tracks to do|progress|finished|manifest|Traceback|Error|WARNING" "$TMP" | tail -n 12 || true
  echo "-- last line: $(tail -n 1 "$TMP")"
  rm -f "$TMP"
else
  echo "no log files yet"
fi

echo
echo "== Finished?"
if az storage blob exists --account-name "$SA" --account-key "$KEY" -c "$BLOB_CONTAINER" \
     -n manifest.parquet --query exists -o tsv | grep -q true; then
  echo "yes: manifest.parquet is in '$BLOB_CONTAINER'"
else
  echo "not yet (manifest.parquet appears when the crawl completes)"
fi
