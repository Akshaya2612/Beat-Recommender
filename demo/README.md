---
title: Beat Recommender
emoji: 🎵
colorFrom: indigo
colorTo: pink
sdk: gradio
sdk_version: "5.49.1"
python_version: "3.11"
app_file: app.py
pinned: false
---

# Stage 4: demo app

Record 10–15 seconds from the microphone (or upload a file) and get the 10 closest songs,
each with a Spotify preview player. The block above is Hugging Face Space configuration;
keep it at the top of this file.

## How it works

```
mic / upload ──> encoder.py (same code as the catalog: decode, 10 s slices)
             ──> MERT on a GPU ──> trained head (head.pt) ──> 128-number unit vector
             ──> FAISS search over index.faiss ──> rows of catalog.parquet ──> results
```

A recording of ~10 s becomes 1 slice (the same way the robustness experiment measures it);
an uploaded full song uses the middle 30 s as 3 slices, like the catalog.

## Deploy as a Hugging Face Space

1. Run the notebook's last cell to upload `head.pt`, `index.faiss` and `catalog.parquet` to a
   private model repo, e.g. `your-username/beat-recommender`.
2. huggingface.co → **New Space** → SDK **Gradio** → hardware **ZeroGPU** (free accounts can host
   up to 2 ZeroGPU Spaces if the account is 30+ days old with a verified email). Private is fine.
3. Upload these files to the Space (Files → Add file → Upload):
   `app.py`, `requirements.txt`, `packages.txt`, this `README.md`, and **`embed/encoder.py`**
   from the repo (it must sit next to `app.py`).
4. Space → **Settings**:
   - Variables: `MODEL_REPO` = `your-username/beat-recommender`
   - Secrets: `HF_TOKEN` = a read token that can access that model repo
5. The Space builds (~5 min), then loads MERT on first start (~1 min). Open it and record.

## Run locally (optional)

```bash
pip install gradio -r demo/requirements.txt          # plus ffmpeg on PATH
MODEL_REPO=your-username/beat-recommender HF_TOKEN=hf_... python demo/app.py
```

## Presentation tips

- Open the Space a few minutes early so it's loaded and warm.
- Use a decent speaker held close to the mic; record 10–15 s from the chorus.
- Keep a backup screen recording of a working run, and use **upload** if the room is noisy.
