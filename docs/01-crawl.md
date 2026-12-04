# Stage 1: select tracks and crawl previews

Output: `deezer/previews/<spotify_track_id>.mp3` (30-second clips) and
`deezer/manifest.parquet` (every selected track with its crawl status) in Azure Blob.

## Before you start

- An Azure subscription (Azure for Students works) and access to **Cloud Shell**
  (portal.azure.com → `>_` → Bash).
- A Hugging Face account that has accepted the
  [Embeat dataset](https://huggingface.co/datasets/GD-Studio/embeat_45m_spotify_tracks) terms
  (it is gated), plus a **Read** token from Settings → Access Tokens.
- Student subscriptions only allow a few regions. Find yours:
  ```bash
  az policy assignment list --query "[].parameters.listOfAllowedLocations.value[]" -o tsv
  ```
  Then set `LOC` in `crawler/azure/config.sh` (or `export LOC=...`). Ours is `northcentralus`.

All names (resource group, storage account, region, container names) live in
`crawler/azure/config.sh`. Teammates sharing the same storage don't change anything.

## Run it

```bash
bash crawler/azure/setup_storage.sh                  # once: storage account, blob container, file share
CONTACT=you@uw.edu bash crawler/azure/deploy.sh      # asks for the Hugging Face token, starts the job
```

The job runs in Azure Container Instances (ACI). Student subscriptions often have **zero VM
quota**, but ACI has its own quota, which is why this is a container job and not a VM.
It keeps running after you close Cloud Shell.

What happens inside the container (`run.sh`):
1. Installs packages.
2. If `tracks.parquet` isn't on the file share yet: downloads the dataset (~9.5 GB, once) and runs
   `select_tracks.py` (~15 min).
3. Runs the crawler (`aci_run.py` → `crawler.py`) until every track has a final status, writes
   `manifest.parquet`, and exits. The container then shows **Succeeded** and stops billing.

## Check on it

```bash
bash crawler/azure/status.sh
```

Shows the container state, the key lines of the latest log, and whether `manifest.parquet`
exists yet. Logs are saved on the file share (`logs/run-<time>.log`), so they survive crashes.
`az container logs` only shows the *current* attempt, and prints `None` while a crashed
container waits to restart.

How to read the log lines:

| Line | Meaning |
|---|---|
| `found N previews already in storage` | on (re)start, N clips were already in Blob and are skipped |
| `N tracks to do` | work left in this run |
| `progress {'done': …, 'no_match': …, 'no_preview': …} \| 7.5 previews/s` | printed every minute |
| `quota hit, pausing 6s` | Deezer's rate limit; occasional lines are normal |
| `finished: {...}` then `wrote manifest.parquet` | done |

## How tracks are selected

`select_tracks.py` (defaults: 100,000 tracks, released 2021 or later):

1. keeps releases from `MIN_YEAR` on;
2. drops tracks without a valid 12-character ISRC (needed to find the song on Deezer);
3. drops obvious reissues (titles with *remaster*, *deluxe*, *anniversary*, *re-recorded*);
4. takes the top 150,000 by Spotify popularity (as of the mid-2025 snapshot);
5. keeps one track per ISRC (the same recording appears on singles, albums and compilations);
6. keeps the top `N_TRACKS`.

Change the selection with `N_TRACKS=50000 MIN_YEAR=2018 CONTACT=... bash crawler/azure/deploy.sh`.
To reselect, delete `tracks.parquet` from the file share first.

## How the crawler behaves

- Looks up each ISRC at `api.deezer.com/track/isrc:<ISRC>` and downloads the preview
  immediately (preview links are signed and expire within hours).
- Paces itself at 8 lookups/s. Deezer allows ~50 per 5 seconds per IP. "Quota exceeded" and
  HTTP 429 responses pause all requests and retry, so nothing is skipped.
- Statuses: `done`, `no_match` (Deezer doesn't have the ISRC), `no_preview` (Deezer has the
  track but no clip), `error` (retried on the next start), `failed` (3 failed attempts).
- **Crash-safe:** progress lives in SQLite on the container's local disk and is copied to the
  file share every 5 minutes. On every start it also lists the previews already in Blob and
  marks them done, so a restart never re-downloads finished clips.
- Identifies itself to Deezer with your email (`CONTACT`) in the User-Agent.

## Changing code while it runs

```bash
bash crawler/azure/update.sh      # uploads crawler/*.py and run.sh to the share, restarts the job
```

## When it's finished

`status.sh` reports `manifest.parquet` present and the container shows **Succeeded**.
Delete the container (the data stays):

```bash
az container delete -g msis510 -n deezer-crawler --yes
```

Our run: ~94% of the 100k selected tracks had a preview on Deezer.
