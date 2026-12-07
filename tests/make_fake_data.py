"""Synthetic data in the exact layout the pipeline produces, with real structure:
songs in the same genre share a direction in embedding space, slices of a song
are noisy copies of it, so a working pipeline should beat random clearly."""
import sys
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import polars as pl

out = Path(sys.argv[1]); (out / "embeddings" / "mert").mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(0)
G = [["dance pop", "pop"], ["rap", "trap"], ["edm", "house"], ["reggaeton", "latin pop"],
     ["indie rock", "modern rock"], ["k-pop"], ["filmi", "desi pop"], ["country"], ["unknown genre"]]
n_songs, n_artists, D = 3000, 400, 768
artist_genre = rng.integers(0, len(G), n_artists)
centroids = rng.standard_normal((len(G), D)) * 1.0
tempo_c = rng.uniform(80, 160, len(G))
common = rng.standard_normal(D) * 5          # big shared component, like real MERT vectors

rows, ids, sl, vecs = [], [], [], []
song_vec = {}
for s in range(n_songs):
    a = rng.integers(0, n_artists); g = artist_genre[a]
    tid = f"sp{s:06d}"
    song = common + centroids[g] + rng.standard_normal(D) * 1.2
    song_vec[tid] = song
    k = 3 if rng.random() > 0.03 else rng.integers(1, 3)
    sv = [song + rng.standard_normal(D) * 0.6 for _ in range(k)]
    for i, v in enumerate(sv):
        ids.append(tid); sl.append(i); vecs.append(v)
    ids.append(tid); sl.append(-1); vecs.append(np.mean(sv, 0))
    rows.append({"track_id": tid, "isrc": f"US{s:010d}", "track_name": f"Song {s}",
                 "album_name": "Album", "artist_name": f"Artist {a}",
                 "artist_genres": G[g], "release_year": 2022, "popularity": float(rng.random()),
                 "tempo": float(tempo_c[g] * rng.choice([1, 1, 1, 2, 0.5]) + rng.normal(0, 4)),
                 "danceability": float(rng.random()), "energy": float(rng.random()),
                 "valence": float(rng.random()), "acousticness": float(rng.random()),
                 "instrumentalness": float(rng.random()), "speechiness": float(rng.random()),
                 "liveness": float(rng.random()), "loudness": float(rng.normal(-7, 2)),
                 "status": "done" if s % 50 else "no_preview",
                 "deezer_id": (int(s) if s % 3 else None), "deezer_bpm": None,
                 "blob_path": f"previews/{tid}.mp3"})
pl.DataFrame(rows).write_parquet(out / "manifest.parquet")

V = np.stack(vecs).astype(np.float32)
half = len(ids) // 2
for p, (a, b) in enumerate([(0, half), (half, len(ids))]):
    t = pa.table({"track_id": pa.array(ids[a:b]), "slice": pa.array(sl[a:b], pa.int8()),
                  "vector": pa.FixedSizeListArray.from_arrays(pa.array(V[a:b].ravel()), D)})
    pq.write_table(t, out / "embeddings" / "mert" / f"part-test-{p:04d}.parquet")
print("fake data written:", n_songs, "songs")

# robustness file: degraded 10 s queries = noisier copies of the song
(out / "embeddings" / "robust").mkdir(parents=True, exist_ok=True)
noise = {"clean": 0.6, "noise": 0.9, "room": 1.2, "phone": 1.5, "all": 2.0}
pick = rng.choice(list(song_vec), 1500, replace=False)
r_ids, r_c, r_v = [], [], []
for t in pick:
    for c, sd in noise.items():
        r_ids.append(t); r_c.append(c); r_v.append(song_vec[t] + rng.standard_normal(D) * sd)
R = np.stack(r_v).astype(np.float32)
pq.write_table(pa.table({"track_id": pa.array(r_ids), "condition": pa.array(r_c),
                         "vector": pa.FixedSizeListArray.from_arrays(pa.array(R.ravel()), D)}),
               out / "embeddings" / "robust" / "mert.parquet")
print("robust rows:", len(r_ids))

# augmented file: degraded copies for ~2,000 songs (training + validation use them)
(out / "embeddings" / "augmented" / "mert").mkdir(parents=True, exist_ok=True)
aug_noise = {"noise": 0.9, "room": 1.2, "phone": 1.5, "all": 2.0}
pick = rng.choice(list(song_vec), 2000, replace=False)
a_ids, a_c, a_v = [], [], []
for t in pick:
    for c, sd in aug_noise.items():
        a_ids.append(t); a_c.append(c); a_v.append(song_vec[t] + rng.standard_normal(D) * sd)
A = np.stack(a_v).astype(np.float32)
pq.write_table(pa.table({"track_id": pa.array(a_ids), "condition": pa.array(a_c),
                         "vector": pa.FixedSizeListArray.from_arrays(pa.array(A.ravel()), D)}),
               out / "embeddings" / "augmented" / "mert" / "part-test-0000.parquet")
print("augmented rows:", len(a_ids))

# catalog BPM from the Modal --bpm job (librosa); a few songs without a beat
(out / "bpm").mkdir(parents=True, exist_ok=True)
song_ids = sorted({t for t, s in zip(ids, sl) if s == -1})
pl.DataFrame({"track_id": song_ids,
              "bpm": pl.Series([None if i % 17 == 0 else float(80 + i % 90) for i in range(len(song_ids))],
                               dtype=pl.Float32)}).write_parquet(out / "bpm" / "all.parquet")
print("bpm rows:", len(song_ids))
