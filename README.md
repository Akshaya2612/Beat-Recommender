# Beat Recommender: find songs that *sound* alike

Play a song (or hold a phone up to a speaker) and get back songs from a catalog of ~94,000
tracks that sound similar: same groove, tempo feel, instrumentation and texture. The system
uses **only the audio**. It has no listening history or user data, so it works for any song,
including ones it has never seen.

Shazam answers *"which recording is this?"* by matching an exact audio fingerprint.
This project answers *"what else sounds like this?"* by learning a vector that describes how
music sounds and searching for the nearest songs.

UW MSIS 510 (Intro to Machine Learning) team project.

## How it works

```mermaid
flowchart LR
    A[Embeat 45M<br/>Spotify metadata] -->|select 100k<br/>2021+ tracks| B[Crawler<br/>Azure Container Instances]
    B -->|30 s previews<br/>via Deezer API| S[(Azure Blob<br/>deezer/)]
    S --> C[Embedding job<br/>Modal GPU, MERT/CLAP]
    C -->|vectors| S
    S --> D[Training & evaluation<br/>Colab notebook]
    D -->|head, index, catalog| S
    S --> E[Demo app<br/>record → similar songs]
```

| Stage | What it does | Runs on | Status |
|---|---|---|---|
| 1. Crawl | Picks the 100k most popular 2021+ tracks, fetches each 30-second preview by ISRC | Azure Container Instances | ~94% of tracks have a preview |
| 2. Embed | Turns each preview into vectors: three 10-second slices + their mean | Modal (L4 GPU) | MERT running |
| 3. Train & evaluate | Baselines, two trained heads, style/groove blend, genre/tempo agreement, robustness, listening test | Google Colab | Run 1 done; v2 ready |
| 4. Demo | Record or upload audio, get the closest songs with a style↔groove slider and BPM | Hugging Face Space (ZeroGPU) | Live ([guide](demo/README.md)) |

All data lives in one Azure storage account, keyed by the Spotify `track_id`
(see [docs/data-layout.md](docs/data-layout.md)).

## Repository layout

```
crawler/                 stage 1
  select_tracks.py         pick tracks from the Embeat dataset
  crawler.py               ISRC -> Deezer preview -> Blob; resumable, rate-limited
  aci_run.py, run.sh       container entry point: checkpoints progress, saves logs
  azure/                   Cloud Shell scripts: setup_storage, deploy, status, update
embed/                   stage 2
  encoder.py               the ONE audio -> vector function (catalog and demo share it)
  embed_modal.py           batch embedding + robustness experiment on Modal GPUs
notebooks/
  stage3_train_evaluate.ipynb   current notebook (v2)
  stage4_hit_eda.ipynb          final exploratory analysis of the lake: coverage, genres, what makes a hit
  embed_free_gpu.ipynb          embedding on a free Kaggle/Colab GPU (same output as embed_modal.py)
  runs/run1_executed.ipynb      first full run, with outputs (the tempo-shortcut finding)
  runs/stage4_hit_eda_executed.ipynb   the analysis above, with outputs
demo/                    stage 4: Gradio app for a Hugging Face Space
docs/                    step-by-step guides, data layout, troubleshooting
tests/                   pytest suite (fake Deezer, fake storage, synthetic data)
```

## Quick start

Everything is run from **Azure Cloud Shell** (portal.azure.com → `>_` → Bash), so no laptop
resources are needed. Clone the repo there first:

```bash
git clone <this repo's URL> && cd beat-recommender
```

**1. Crawl** ([full guide](docs/01-crawl.md))
```bash
bash crawler/azure/setup_storage.sh                       # once
CONTACT=you@uw.edu bash crawler/azure/deploy.sh           # starts the crawl (~5 h)
bash crawler/azure/status.sh                              # progress, any time
```

**2. Embed** ([full guide](docs/02-embed.md))
```bash
pip install --user modal && export PATH="$HOME/.local/bin:$PATH" && modal setup
modal secret create azure-storage AZURE_STORAGE_CONNECTION_STRING="$(az storage account show-connection-string -g msis510 -n fundamentalsofml510 -o tsv)"
cd embed
modal run --detach embed_modal.py                         # MERT, ~1 h for 94k songs
modal run embed_modal.py --robust                         # robustness experiment, ~10 min
modal run --detach embed_modal.py --augment               # degraded copies for training, ~40 min
# out of Modal credits? notebooks/embed_free_gpu.ipynb does the same on a free Kaggle/Colab GPU
modal run --detach embed_modal.py --model clap            # optional comparison model
```

**3. Train and evaluate** ([full guide](docs/03-notebook.md))
1. Open [colab.research.google.com](https://colab.research.google.com) → File → Upload notebook → `notebooks/stage3_train_evaluate.ipynb`.
2. Runtime → Change runtime type → **T4 GPU** (CPU works, just slower).
3. Left sidebar → 🔑 **Secrets** → add `AZURE_CONN` = your storage connection string, and turn on notebook access.
4. Runtime → Run all. Results, the trained head and the listening-test sheet are written back to Azure.

## Costs and time (100k tracks)

| Step | Time | Cost |
|---|---|---|
| Track selection + crawl (1 vCPU container) | ~5 h | well under $1 |
| MERT embeddings (up to 4 × L4) | ~1 h | a few dollars of Modal credit |
| Robustness experiment | ~10 min | < $1 |
| Notebook (Colab T4) | ~15 min | free |
| Storage (~50 GB previews + ~1 GB vectors) | ongoing | ~$1/month |

## Tests

```bash
pip install -r requirements-dev.txt     # also needs ffmpeg on PATH
pytest                                  # ~2 min; skip the notebook run with: pytest -m "not slow"
```

The suite runs the crawler against a fake Deezer server (including quota errors, crashes and
restarts), checks the audio encoder on real mp3/m4a/webm/wav files, checks the embedding job's
output format, and executes the whole notebook on synthetic data in the real file layout.

## Data and licensing

- **Metadata:** [Embeat 45M Spotify tracks](https://huggingface.co/datasets/GD-Studio/embeat_45m_spotify_tracks),
  CC BY-NC (non-commercial, attribution). It originates from a public scrape of Spotify metadata;
  Spotify disputes how parts of that scrape were obtained. This project uses metadata only.
- **Audio:** 30-second previews from Deezer's public API, used for coursework only. The previews
  are copyrighted and are **not redistributed**: this repo contains no audio, and the storage
  account is private. Anyone can rebuild the audio set from the track IDs with the crawler.
- **Models:** [MERT-v1-95M](https://huggingface.co/m-a-p/MERT-v1-95M) and
  [CLAP](https://huggingface.co/laion/clap-htsat-unfused), open weights.

See [docs/data-and-licensing.md](docs/data-and-licensing.md) for what can and can't be shared.

## Working on this repo

- **Never commit secrets.** Connection strings, keys and tokens go in Cloud Shell variables,
  Modal secrets or Colab secrets. `.gitignore` blocks the common file types, but check `git diff` anyway.
- Clear notebook outputs before committing (Edit → Clear all outputs) to keep diffs readable.
- Something broke? [docs/troubleshooting.md](docs/troubleshooting.md) lists every issue we hit
  and its fix.
