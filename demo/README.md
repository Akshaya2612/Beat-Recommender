# Stage 4: demo app (planned)

Record a few seconds from the microphone (or upload a file) and get the closest songs.

## Design

```
mic / upload ──> encoder.prepare()  (same code as the catalog: decode, 10 s slices)
             ──> MERT (GPU) ──> trained head (models/head.pt) ──> unit vector
             ──> FAISS search (models/index.faiss) ──> catalog.parquet rows ──> results with links
```

- **UI:** Gradio. Its `Audio` input records from the browser microphone out of the box.
- **Hosting:** a Hugging Face Space on ZeroGPU (free personal accounts can host up to 2 if the
  account is 30+ days old with a verified email), otherwise a Modal web endpoint.
- **Model files:** `head.pt`, `index.faiss`, `catalog.parquet` from a **private** Hugging Face
  model repo (the notebook's last cell uploads them). MERT itself loads from its public repo.
- Recordings are encoded as one 10-second slice, the same way the robustness experiment
  measures them.

## Demo tips

- Play through a decent speaker held close to the mic; record 10–15 s from the chorus.
- Keep one container warm during the presentation (Modal: `min_containers=1`), since the first
  request after idle waits 10–30 s for MERT to load.
- Record a backup video of a working run in case the live demo fails.
