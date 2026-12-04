# Stage 3: training and evaluation notebook

`notebooks/stage3_train_evaluate.ipynb`. Run it after the crawl has written
`manifest.parquet` and the embedding job has finished.

## Run in Colab

1. [colab.research.google.com](https://colab.research.google.com) → File → Upload notebook.
2. Runtime → Change runtime type → **T4 GPU**.
3. Left sidebar → 🔑 Secrets → add `AZURE_CONN` (the storage connection string from
   `az storage account show-connection-string -g msis510 -n fundamentalsofml510 -o tsv`),
   and turn on notebook access.
4. Runtime → Run all (~15 minutes; the downloads take most of it).

## What each section produces

| Section | Output |
|---|---|
| 1. Load data | manifest + vectors downloaded from Azure |
| 2. Explore | crawl coverage, genre mix, tempo histogram, coverage by year and popularity, artist concentration |
| 3. Split by artist | ~20% of artists held out; every evaluation uses only songs by unseen artists |
| 4. Baselines | random, Spotify audio features, frozen MERT (and CLAP if available) |
| 5. Contrastive head | trained 768 → 128 layer; loss curve |
| 6. Genre classifier | logistic regression on each representation; confusion matrix |
| 7. Clusters and map | k-means vs genre (NMI, ARI); 2D t-SNE map colored by genre |
| 8. Logistic regression (statsmodels) | P(same genre) ~ cosine similarity, per representation |
| 9. Robustness | own-song recall (top-1, top-10, median rank) under each degradation |
| 10. Error analysis | agreement per genre; worst queries with their matches |
| 11. Export | `models/head.pt`, `models/index.faiss`, `models/catalog.parquet` |
| 12. Listening test | `results/listening_test.csv` + `results/listening_key.csv` |
| 13. Save | uploads to Azure; optional push to a private Hugging Face repo |

## Evaluation design (and its limits)

**Held-out artists.** Test songs come from artists the model never trained on, and a song's
neighbors exclude its own artist. Otherwise "same singer" would count as success. The
`same_artist@10` column shows how often the raw neighbors are the same artist.

**Metrics.** For each test song, the 10 nearest catalog songs:
- `genre@10`: share with the same broad genre;
- `tempo@10`: share within 8% of the tempo, counting half/double time (85 ≈ 170 BPM).

**Genre labels are a proxy.** Spotify assigns thousands of micro-genres to *artists*. The
notebook maps them to ~15 broad buckets with keyword rules (`BUCKETS`). Limits to state
in the write-up:
- buckets mix **region** (south asian, latin, k/j-pop, afro) with **sound** (hip-hop,
  electronic), so a Punjabi trap song matched with an Atlanta trap song counts as a miss;
- rule order decides ties ("latin hip hop" → latin) and substring matching has edge cases;
- labels belong to the artist, not the individual song.

A hand audit of ~100 artists' assigned buckets gives a label-accuracy number to report.

**The listening test is the direct measure.** 30 test songs × 3 systems × top 5 matches,
with systems shuffled as A/B/C per song. Each teammate rates every match 1–5 without looking
at `listening_key.csv`, then join the ratings to the key and compare mean scores per method.

## Contrastive head

Inputs are the 10-second slice vectors, standardized. Two different slices of the same song
form a positive pair; other songs in the batch are negatives (InfoNCE, temperature 0.1, 15
epochs, batch 512). No labels are used in training. A song's vector is the normalized mean
of its slices passed through the head; a 10-second recording uses its single slice.
