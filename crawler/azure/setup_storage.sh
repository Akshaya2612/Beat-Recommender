#!/usr/bin/env bash
# One-time: resource group, storage account, blob container and file share.
# Safe to rerun; existing resources are left as they are.
set -euo pipefail
source "$(dirname "$0")/config.sh"

if ! az group show -n "$RG" -o none 2>/dev/null; then
  az group create -n "$RG" -l "$LOC" -o none && echo "created resource group $RG"
fi
if ! az storage account show -n "$SA" -g "$RG" -o none 2>/dev/null; then
  az storage account create -n "$SA" -g "$RG" -l "$LOC" --sku Standard_LRS --kind StorageV2 -o none
  echo "created storage account $SA in $LOC"
fi

KEY=$(storage_key)
az storage container create -n "$BLOB_CONTAINER" --account-name "$SA" --account-key "$KEY" -o none
az storage share-rm create -g "$RG" --storage-account "$SA" -n "$SHARE" --quota 50 -o none 2>/dev/null \
  || echo "file share $SHARE already exists"
az provider register -n Microsoft.ContainerInstance --wait

echo "Storage ready: blob container '$BLOB_CONTAINER', file share '$SHARE' in account '$SA'."
