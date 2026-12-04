# Data layout

Everything is keyed by the **Spotify `track_id`**. The ISRC is only used to find the song on
Deezer; after that, every file refers to `track_id`.

```
Spotify track_id ──(ISRC)──> Deezer track ──> preview saved as <track_id>.mp3
```

## Azure Blob container `deezer`

| Path | Written by | Contents |
|---|---|---|
| `previews/<track_id>.mp3` | crawler | 30-second preview |
| `manifest.parquet` | crawler (at the end) | every selected track: Embeat metadata + `status`, `deezer_id`, `deezer_bpm`, `blob_path`, `bytes`, `error` |
| `embeddings/mert/part-*.parquet` | embed job | `track_id` · `slice` · `vector` (768 × float32) |
| `embeddings/mert/part-*.ids` | embed job | track ids in that part (marks them done) |
| `embeddings/clap/…` | embed job (optional) | same, 512-dim |
| `embeddings/robust/mert.parquet` | `--robust` | `track_id` · `condition` · `vector` (evaluation only) |
| `embeddings/augmented/mert/part-*.parquet` | `--augment` | `track_id` · `condition` · `vector` (training head v2) |
| `models/head.pt` | notebook | trained groove head (v2) + input scaling (`mu`, `sigma`) |
| `models/style.npy`, `models/style_center.npy` | notebook | style vectors (frozen MERT or CLAP, float16) and their centering vector |
| `models/blend.json` | notebook | style model and the style/groove weight chosen on validation |
| `models/index.faiss` | notebook | one 128-dim groove vector per catalog song (inner product = cosine) |
| `models/catalog.parquet` | notebook | row *i* = index row *i*: name, artist, genre, tempo, Spotify/Deezer links |
| `results/*.csv` | notebook | metrics, robustness, listening-test sheet + key |

`slice`: 0, 1, 2 = the three 10-second slices; **-1 = their mean** (use this for search).

Tracks recovered after a crawler restart have `status = done` but no `deezer_id`/`deezer_bpm`
(that detail was in the lost progress file). Spotify's own `tempo` column covers tempo.

## Azure file share `work` (crawler only)

| Path | Contents |
|---|---|
| `crawler.py`, `select_tracks.py`, `aci_run.py`, `run.sh` | code the container runs |
| `tracks.parquet` | the selected tracks (input to the crawler) |
| `state.db` | crawl progress checkpoint (every 5 min) |
| `logs/run-<time>.log` | full output of each container start |

## Reading it from Python

```python
import polars as pl
opts = {"account_name": "fundamentalsofml510", "sas_token": "..."}   # read-only SAS from the portal

m = pl.read_parquet("az://deezer/manifest.parquet", storage_options=opts)
songs = m.filter(pl.col("status") == "done")

emb = pl.read_parquet("az://deezer/embeddings/mert/*.parquet", storage_options=opts)
song_vecs = emb.filter(pl.col("slice") == -1)
data = songs.join(song_vecs, on="track_id")       # metadata + one vector per song
```

Teammates: create a read-only SAS for the `deezer` container in the portal (storage account →
Containers → deezer → Shared access tokens → Read + List).
