# Stage 3: training and evaluation notebook

`notebooks/stage3_train_evaluate.ipynb` (v2). The first full run, with all outputs, is kept as
`notebooks/runs/run1_executed.ipynb`.

Run it after the crawl has written `manifest.parquet` and the embedding jobs have finished. For the
full v2 training, also run `modal run --detach embed_modal.py --augment` first (without it, head v2
trains without degraded pairs and the validation mic test is skipped).

## Run on Kaggle (free GPU when Colab's is used up)

1. kaggle.com → Settings: verify your phone (needed for GPU and internet) and **Link your GitHub
   account** (needed to open notebooks from a private repo).
2. Open with the **Open in Kaggle** badge at the top of the notebook on GitHub (or Create → New
   Notebook → File → Import Notebook → GitHub).
3. Right panel → Session options: **Accelerator** = GPU T4 ×2 (or P100), **Internet** = On.
4. Add-ons → **Secrets** → add `AZURE_CONN` and `HF_TOKEN` and tick both for this notebook.
5. Run All. The first cell prints `running on: kaggle`.

The same notebook runs in Colab, Kaggle or locally: it reads secrets from Colab Secrets, Kaggle
Secrets, environment variables, or asks for them. No platform-specific branches are needed.
On CPU it also works (~45–60 min instead of ~25).

## Run in Colab

1. Open with the badge at the top of the notebook on GitHub, or File → Upload notebook.
2. Runtime → Change runtime type → **T4 GPU**.
3. Left sidebar → 🔑 Secrets → add `AZURE_CONN` (from
   `az storage account show-connection-string -g msis510 -n fundamentalsofml510 -o tsv`) and, to
   update the demo, `HF_TOKEN` (a Hugging Face **write** token). Turn on notebook access for both.
4. Runtime → Run all (~25 minutes: downloads, two trainings with per-epoch validation, the blend sweep).
5. Restart the demo Space so it loads the new model files.

## What each section produces

| Section | Output |
|---|---|
| 1. Load data | manifest, MERT (and CLAP) vectors, robustness and augmented copies |
| 2. Explore | coverage, genre mix, tempo, coverage by year/popularity; **genre audit**: artists with no Spotify genres, top 50 unmatched genre names, `genre_audit.csv` for a hand check |
| 3. Split | train / validation (~10% of artists) / test (~20%); test split identical to run 1 |
| 4. Baselines | random, Spotify audio features, frozen MERT (and CLAP) |
| 5. Head v1 | slice-pair training, epoch picked on validation |
| 6. Head v2 | harder pairs: tempo-grouped batches, same-artist and degraded pairs |
| 7. Blend | style (frozen MERT/CLAP) + groove (head v2); weight α picked on validation; curve |
| 8. Genre classifier | logistic regression per representation; confusion matrix for the final blend |
| 9. Clusters and map | k-means vs genre (NMI, ARI); t-SNE map of the final blend |
| 10. Logistic regression (statsmodels) | P(same genre) ~ cosine similarity, per representation |
| 11. Robustness | own-song recall under noise / room / phone / all, for frozen, v1, v2, blend |
| 12. Error analysis | agreement per genre; worst queries with BPM |
| 13. Export | `head.pt`, `index.faiss`, `style.npy`, `style_center.npy`, `blend.json`, `catalog.parquet` |
| 14. Listening test | 30 songs × frozen MERT / head v1 / final blend, blind A/B/C |
| 15. Save | Azure `models/` and `results/`; private Hugging Face model repo for the demo |

## Run 1 finding: the tempo shortcut

Head v1 trains on pairs of 10-second slices from the same preview. In run 1 it raised tempo
agreement from 0.34 (frozen MERT) to 0.83 while genre clustering fell (NMI 0.17 → 0.05) and the
statsmodels genre signal halved. Tempo is the one property guaranteed identical between two slices
of a song, so the model learned a tempo detector. Live microphone queries were also weak: with room
echo, phone speaker and noise combined, only 6.5% found their own song in the top 10.

## Head v2: harder pairs

- **Tempo-grouped batches:** songs are sorted by tempo (half/double time folded into 70–140 BPM) and
  batched in order, so every batch has nearly the same tempo and tempo cannot separate songs.
- **Same-artist pairs** (30%): another song by the same training artist is a positive; other
  same-artist songs are masked out of the negatives.
- **Degraded pairs** (40%, needs `--augment`): a clean slice paired with a noisy / echoey /
  phone-filtered copy of the same song.
- The rest (30%): another clean slice of the same song.

## Model selection (all on validation, never on test)

Each training run keeps the epoch with the best validation score = genre@10 + mic@10, where mic@10 is
how often a phone/"all"-degraded copy of a validation song finds its own song in the top 10. The blend
weight α is chosen the same way over α = 0, 0.1, …, 1. Test numbers are reported once, at the end.

## Evaluation design (and its limits)

- **Held-out artists:** test songs come from artists never seen in training, and neighbors exclude
  the query's own artist. `same_artist@10` shows how often raw neighbors are the same artist.
- **Metrics:** `genre@10` (share of the 10 nearest songs with the same broad genre), `tempo@10`
  (within 8%, counting half/double time).
- **Genre labels are a proxy:** artist-level Spotify genres mapped to ~20 buckets by keyword rules.
  Buckets mix region (latin, south asian, asian pop, afro, middle eastern) with sound (hip-hop,
  electronic); rule order decides ties; many artists have no genres at all (they count as "other"
  and are left out of genre metrics). Report the hand-audit accuracy from `genre_audit.csv`.
- **The listening test is the direct measure:** each teammate rates every match 1–5 without looking
  at `listening_key.csv`; then join to the key and compare mean ratings per system.
