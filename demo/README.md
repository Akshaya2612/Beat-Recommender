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

Record 10–15 seconds from the microphone (or upload a file) and get the 10 closest songs, each with
its BPM and a Spotify preview player. The block above is Hugging Face Space configuration; keep it at
the top of this file. (Gradio 6 can't be used: it needs `huggingface_hub>=1`, which conflicts with the
`transformers` version MERT runs on.)

## What it shows

- **Your clip's tempo** (detected with librosa) and how many matches share it.
- **Each match's BPM**, with a ✓ when it is the same tempo, half-time or double-time.
- **Style ◀──▶ Groove slider** (when the model repo has `blend.json`): re-ranks instantly, without
  re-recording. Left = overall sound and genre (frozen MERT or CLAP); right = rhythm and feel (the
  trained head, tempo-driven, more robust to mic noise). It starts at the mix chosen on validation.

## How it works

```
mic / upload ──> encoder.py (same code as the catalog: decode, 10 s slices)
             ──> MERT on a GPU ──┬─> trained head (head.pt) ──> groove vector ─┐
                                 └─> minus style_center ──────> style vector  ─┤
                                                                               ├─> score = a·style + (1−a)·groove
             catalog: index.faiss (groove) + style.npy (style) ────────────────┘   top 10 -> catalog.parquet
```

## Deploy as a Hugging Face Space

1. Run the notebook to the end; its last cell uploads the model files to a private model repo
   (`akshayaGPT/beat-recommender`).
2. huggingface.co → **New Space** → SDK **Gradio**, template **Blank**, hardware **ZeroGPU**.
3. Upload `app.py`, `requirements.txt`, `packages.txt`, this `README.md`, and **`embed/encoder.py`**.
4. Space → **Settings**: variable `MODEL_REPO` = `akshayaGPT/beat-recommender`; secret `HF_TOKEN` =
   a read token for that repo. Optional variable `MODEL_REVISION` = a commit id from the model repo's
   history, to pin an older model (leave unset for the latest).
5. The logs show `ready: 93,704 songs, … style=mert …` when it's up.

## Updating the model

Re-run the notebook (it overwrites the model repo files), then Space → Settings → **Restart this
Space**. Only re-upload Space files when `app.py`, `encoder.py` or the requirements change; if
`encoder.py` changes, the catalog must be re-embedded too. The app also runs with older model repos
that lack `blend.json` (no slider, groove only).

## Presentation tips

- Open the Space a few minutes early so it's loaded and warm.
- Use a decent speaker held close to the mic; record 10–15 s from the chorus.
- Show the slider: the same clip at full "groove" (same-tempo songs) vs full "style".
- Keep a backup screen recording, and use **upload** if the room is noisy.

## Tempo tie-break

If the model repo has `bpm.parquet` (from `modal run embed_modal.py --bpm`), the demo shows catalog
BPM measured with the same librosa function as your clip. It also re-orders the 50 closest-sounding
songs, giving a small bonus to those at the same tempo (or half or double). The Space variable
`TEMPO_WEIGHT` overrides the bonus that notebook 3 chose on validation and saved in `blend.json` (`0` turns it off; with neither, 0.05). The result HTML shape is unchanged.
