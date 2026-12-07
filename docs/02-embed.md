# Stage 2: turn previews into vectors (Modal GPU)

Output: `deezer/embeddings/mert/part-*.parquet` (and optionally `clap/`), plus
`deezer/embeddings/robust/mert.parquet` for the robustness experiment.

## One-time setup (Azure Cloud Shell)

```bash
pip install --user modal
export PATH="$HOME/.local/bin:$PATH"
modal setup          # prints a link; log in to Modal in the browser

modal secret create azure-storage \
  AZURE_STORAGE_CONNECTION_STRING="$(az storage account show-connection-string -g msis510 -n fundamentalsofml510 -o tsv)"
```

Modal requires a **payment method on file for any GPU**, even though usage is covered by
the monthly free credits ($30/month with a card). Set a low spending limit in Modal's settings.

## Run

```bash
cd embed
modal run embed_modal.py --limit 200            # trial on 200 clips: check it works first
modal run --detach embed_modal.py               # everything crawled so far (~1 h for 94k)
modal run --detach embed_modal.py --model clap  # optional second model
modal run embed_modal.py --robust               # robustness experiment (~10 min)
modal run --detach embed_modal.py --augment     # degraded copies for training head v2 (~40 min)
```

- **Always use `--detach` for long runs.** Without it, closing Cloud Shell (or its ~20-minute
  idle timeout) stops the job.
- **Incremental:** it skips tracks that are already embedded, so run it again after the crawl
  finishes to pick up late clips. A failed batch is simply retried on the next run.
- Watch progress at modal.com → Apps → `beat-embeddings`. The first line of a run reads
  `N clips available, M already embedded, K to do`.

## What it computes

`encoder.py` is the single function that turns audio into vectors. The demo imports the
same file, so uploads and mic recordings are processed exactly like the catalog:

1. decode any format with ffmpeg to mono audio at the model's sample rate (24 kHz for MERT);
2. take a 30-second window (middle of a full song; previews and recordings as they are);
3. split into 10-second slices (3 for a preview, 1 for a ~10-second recording);
4. one vector per slice, plus their mean.

**MERT** (`m-a-p/MERT-v1-95M`): hidden states averaged over time, then over all 13 layers →
768 numbers per slice. **CLAP** (`laion/clap-htsat-unfused`): audio embedding → 512 numbers.

Up to 4 L4 GPUs run in parallel, 2,000 songs per batch (~4–5 min each).

## No Modal credits? Use the free-GPU notebook

`notebooks/embed_free_gpu.ipynb` does the same embedding job on a free Kaggle or Colab GPU and writes
identical files to Azure, so the training notebook and demo can't tell the difference. It also skips
anything already embedded (on Modal or by an earlier notebook run).

1. Open it with the **Open in Kaggle** (or Colab) badge on GitHub.
2. Kaggle: Session options → Accelerator **GPU**, Internet **On**; Add-ons → Secrets → `AZURE_CONN`.
   Colab: Runtime → T4 GPU; 🔑 Secrets → `AZURE_CONN`.
3. Run all. It prints `N clips available, M already embedded, K to do`, then one line per 2,000 clips
   with the speed and time left. Expect roughly 1.5–2.5 hours for ~90k clips on a T4.
4. If the session stops (Kaggle's limit is 12 hours, Colab's is shorter), run it again; it continues.

Set `MODEL = "clap"` in the config cell to finish CLAP the same way. After changing
`embed/encoder.py`, regenerate the notebook with `python tools/build_embed_notebook.py`.

## Degraded copies for training (`--augment`)

```bash
modal run --detach embed_modal.py --augment      # ~50k random songs x 4 conditions, ~40 min, a few dollars
```

For a fixed random sample of songs (the same sample on every run, so it is resumable), cuts a
10-second query at a random point and degrades it four ways (`noise`, `room`, `phone`, `all`).
Writes `embeddings/augmented/mert/part-*.parquet` (`track_id` · `condition` · `vector`). The
notebook's head v2 pairs these with clean slices of the same song, and uses validation artists'
copies for its "mic test". Test artists' copies are never used for training.

## Robustness experiment (`--robust`)

For ~1,500 random catalog songs: cut a 10-second query at a random offset (not aligned with
the stored slices), then make five versions: `clean`, `noise` (10 dB SNR), `room` (simulated
echo, 0.5 s decay), `phone` (300–3,400 Hz band-pass + mild clipping), and `all` (room + phone
+ noise). The notebook checks whether each version still finds its own original song.

## Known messages

- *"Some weights of MERTModel were not initialized … pos_conv_embed …"*: cosmetic. Newer
  PyTorch renames weight-normalized layers. The encoder re-copies those weights from the
  checkpoint and prints `MERT pos_conv check: max difference before restore = 0 (already
  loaded, warning was harmless)`. If it ever says `WAS RANDOM, now fixed`, delete
  `embeddings/mert/` and rerun, since earlier vectors would be off.
- *`torch.load` weights_only FutureWarning*: harmless.

## Catalog BPM (CPU only, no re-embedding)

```bash
modal run --detach embed_modal.py --bpm
```

Measures every preview's tempo with `encoder.estimate_bpm`, the same librosa function the demo
uses on your clip, so both sides make the same mistakes (a 140 BPM trap song reads as 70 on both).
It doesn't touch the MERT vectors. Output: `bpm/part-*.parquet` per shard and `bpm/all.parquet`
combined. It's incremental, so rerun it after new batches. Copy `bpm/all.parquet` to the model repo as
`bpm.parquet`, and the demo uses it to break ties among the 50 closest-sounding songs.
