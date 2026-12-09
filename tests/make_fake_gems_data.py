"""Synthetic inputs for notebooks/stage5_hidden_gems.ipynb, in the real layout:
<out>/hf/{catalog.parquet, style.npy, style_center.npy} and <out>/azure/{manifest.parquet, embeddings/mert/part-*.parquet|.ids}."""
import sys
from pathlib import Path

import numpy as np
import polars as pl

out = Path(sys.argv[1]); rng = np.random.default_rng(0)
N, M, D = 3000, 400, 768
genres = ["rock", "pop", "latin", "hip-hop"]
centres = rng.standard_normal((4, D)).astype(np.float32) * 3

g = rng.integers(0, 4, N)
X = centres[g] + rng.standard_normal((N, D)).astype(np.float32)
center = X.mean(0)
style = (X - center) / np.linalg.norm(X - center, axis=1, keepdims=True)
feats = {f: rng.random(N).tolist() for f in ["danceability", "energy", "valence", "acousticness", "instrumentalness", "speechiness"]}
(out / "hf").mkdir(parents=True, exist_ok=True)
pl.DataFrame({"track_id": [f"c{i:05d}" for i in range(N)], "name": [f"Song {i}" for i in range(N)],
              "artist": [f"Artist {i % 400}" for i in range(N)], "genre": [genres[i] for i in g],
              "release_year": rng.integers(1985, 2025, N).tolist(), "popularity": rng.beta(5, 4, N).tolist(),
              "tempo": rng.choice([85.0, 120.0, 128.0, 170.0], N).tolist(), **feats}).write_parquet(out / "hf" / "catalog.parquet")
np.save(out / "hf" / "style.npy", style.astype(np.float16)); np.save(out / "hf" / "style_center.npy", center)

# root manifest: an older batch (already in the catalog) and the new unpopular batch 5
gn = rng.integers(0, 4, M)
Xn = centres[gn] + rng.standard_normal((M, D)).astype(np.float32)
ids = [f"u{i:05d}" for i in range(M)]
nf = {f: rng.random(M).tolist() for f in ["danceability", "energy", "valence", "acousticness", "instrumentalness", "speechiness"]}
new = pl.DataFrame({"track_id": ids, "track_name": [("Rain Sounds for Sleep" if i % 40 == 0 else f"Deep cut {i}") for i in range(M)],
                    "artist_name": [f"Small Artist {i % 150}" for i in range(M)],
                    "artist_genres": [("sleep, white noise" if i % 40 == 0 else "indie pop") for i in range(M)],
                    "release_year": rng.integers(2000, 2025, M).tolist(), "popularity": rng.beta(2, 9, M).tolist(),
                    "tempo": rng.choice([90.0, 120.0, 170.0], M).tolist(), **nf,
                    "batch": [5] * M, "status": ["done" if i % 25 else "no_preview" for i in range(M)]})
old = pl.DataFrame({"track_id": ["c00001", "c00002"], "track_name": ["Song 1", "Song 2"], "artist_name": ["Artist 1", "Artist 2"],
                    "artist_genres": ["rock", "pop"], "release_year": [2001, 2002], "popularity": [0.6, 0.7], "tempo": [120.0, 128.0],
                    **{f: [0.5, 0.5] for f in nf}, "batch": [1, 1], "status": ["done", "done"]})
A = out / "azure" / "embeddings" / "mert"; A.mkdir(parents=True, exist_ok=True)
old.write_parquet(out / "azure" / "manifest.parquet")
(out / "azure" / "merged").mkdir(parents=True, exist_ok=True)
pl.DataFrame({"track_id": [f"c{i:05d}" for i in range(N)],
              "artist_genres": [("sleep, white noise" if i % 50 == 0 else "pop") for i in range(N)]}).write_parquet(
    out / "azure" / "merged" / "manifest.parquet")                      # crawl of batch 5 not finished yet
(out / "azure" / "share").mkdir(parents=True, exist_ok=True)
pl.concat([old, new]).drop("status").write_parquet(out / "azure" / "share" / "tracks.parquet")
done = [i for i in range(M) if i % 25]
for p, chunk in enumerate([done[: len(done) // 2], done[len(done) // 2:]]):
    rows = []
    for i in chunk:
        for sl in (0, 1, 2, -1):
            rows.append({"track_id": ids[i], "slice": sl, "vector": (Xn[i] + (0 if sl == -1 else 0.1 * rng.standard_normal(D))).tolist()})
    pl.DataFrame(rows, schema={"track_id": pl.Utf8, "slice": pl.Int8, "vector": pl.Array(pl.Float32, D)}).write_parquet(A / f"part-new-{p:04d}.parquet")
    (A / f"part-new-{p:04d}.ids").write_text("\n".join(ids[i] for i in chunk))
# an unrelated older part, which the notebook should not need to read
pl.DataFrame([{"track_id": "c00001", "slice": -1, "vector": X[1].tolist()}],
             schema={"track_id": pl.Utf8, "slice": pl.Int8, "vector": pl.Array(pl.Float32, D)}).write_parquet(A / "part-old-0000.parquet")
(A / "part-old-0000.ids").write_text("c00001")
print("fake gems data in", out)
