# Shared settings for the Azure scripts. Override any value by exporting it first,
# e.g.  SA=myaccount LOC=westus3 bash crawler/azure/setup_storage.sh
RG="${RG:-msis510}"                          # resource group
SA="${SA:-fundamentalsofml510}"              # storage account (globally unique name)
LOC="${LOC:-northcentralus}"                 # must be a region your subscription allows
BLOB_CONTAINER="${BLOB_CONTAINER:-deezer}"   # where previews, embeddings, models go
SHARE="${SHARE:-work}"                       # file share: crawler code, tracks.parquet, progress, logs
ACI_NAME="${ACI_NAME:-deezer-crawler}"       # Azure Container Instances job name
IMAGE="${IMAGE:-python:3.12-slim}"           # if Docker Hub rate-limits: mcr.microsoft.com/devcontainers/python:3.12

CRAWLER_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CRAWLER_FILES=(crawler.py select_tracks.py aci_run.py run.sh)

storage_key() { az storage account keys list -g "$RG" -n "$SA" --query "[0].value" -o tsv; }
storage_conn() { az storage account show-connection-string -g "$RG" -n "$SA" -o tsv; }

upload_crawler_code() {   # $1 = storage key
  for f in "${CRAWLER_FILES[@]}"; do
    az storage file upload --account-name "$SA" --account-key "$1" --share-name "$SHARE" \
      --source "$CRAWLER_DIR/$f" --path "$f" -o none
    echo "  uploaded $f"
  done
}
