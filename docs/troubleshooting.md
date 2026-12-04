# Troubleshooting

Every issue we hit while building this, with the fix.

## Azure

| Symptom | Cause | Fix |
|---|---|---|
| `RequestDisallowedByAzure … best available regions` | Student subscriptions only allow a few regions | List them: `az policy assignment list --query "[].parameters.listOfAllowedLocations.value[]" -o tsv`, set `LOC` |
| `InvalidResourceGroupLocation … already exists in location` | A resource group's region can't change | Keep the existing group; resources inside it can live in any allowed region |
| Portal: `Cannot read properties of null (reading 'deploymentMode')` | Portal bug after a failed deployment | Reload and start the form fresh (not "Redeploy"), or use the CLI scripts |
| `QuotaExceeded … Cores quota … Current Limit: 0` on VM create | No VM quota on the subscription | Use the container job (ACI has its own quota); that's what `deploy.sh` does |
| `toomanyrequests` pulling the image | Docker Hub anonymous pull limit | `IMAGE=mcr.microsoft.com/devcontainers/python:3.12 CONTACT=… bash crawler/azure/deploy.sh` |
| `az container logs` prints `None` | The current attempt crashed and the container is waiting to restart | `bash crawler/azure/status.sh` reads the saved log from the file share |
| Container `Running` with many restarts | Crash loop | `status.sh` shows the error; exit code 1 = Python error, 137 = out of memory |
| `az … download` error `No such file or directory: 'x/…'` | `--dest` points at an existing folder | Use a new file path, e.g. `--dest ~/crawler.txt` |
| `az storage file upload` prints its help text | An input variable (`$SA`, `$KEY`) was empty, usually after Cloud Shell reset | Re-set the variables, or use the scripts (they look up the key themselves) |
| Cloud Shell variables gone | Sessions reset after ~20 min idle | Re-run the variable lines; use `--detach` / the container job for anything long |

## Crawler

| Symptom | Cause | Fix |
|---|---|---|
| Restart loop right at the end of the crawl, each attempt dying in ~20 s | Manifest export inferred column types from leading NULLs | Fixed in `crawler.py` (explicit schema); regression test in `tests/test_crawler.py` |
| After a restart, `done` counts up from 0 | Old code without the startup check; or the progress file was lost | Current `aci_run.py` rebuilds progress from the previews in Blob (`found N previews…`) |
| Occasional `quota hit, pausing 6s` or HTTP 429 | Deezer rate limit | Expected; requests pause and retry. If most lines are 429s, lower `API_RATE` (e.g. 4) |
| SQLite errors on the file share | SQLite and SMB network shares don't mix | Progress runs on local disk and is *copied* to the share; never open the DB on the share |

## Modal / embeddings

| Symptom | Cause | Fix |
|---|---|---|
| `Please add a payment method to use L4/T4 GPU functions` | Modal requires a card for any GPU | Add one in Modal settings (credits still cover usage); set a spending limit |
| `pyarrow requires NumPy 2.0 or newer, found 1.26.4` | Newest pyarrow vs. the pinned NumPy 1 | `pyarrow==17.0.0` is pinned in `embed_modal.py` |
| `Some weights of MERTModel were not initialized … pos_conv_embed` | PyTorch renamed weight-norm parameters | Harmless; see the `MERT pos_conv check` line (must say difference 0) |
| Run stopped after a few batches | Not started with `--detach`, and Cloud Shell disconnected | `modal run --detach embed_modal.py`; finished batches are skipped |

## Colab

| Symptom | Fix |
|---|---|
| `KeyError: none of (...) found` in section 1 | The manifest's column names differ; the error lists the real names. Add yours to the `pick(...)` call |
| `SecretNotFoundError` | Add `AZURE_CONN` under 🔑 Secrets and toggle notebook access on |
| Out of memory | Runtime → Change runtime type → High-RAM, or use a GPU runtime (more RAM) |
