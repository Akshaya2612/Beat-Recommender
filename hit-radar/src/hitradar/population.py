"""One row per Embeat track (the whole table, ~45M) with the ingestion flags next to the Spotify columns.

    from hitradar.population import load_population
    P = load_population(manifest="data/interim/merged_manifest.parquet")

Built once by streaming the raw shards (about 10 minutes, ~3 GB on disk) and cached in data/processed/analysis/.
Flags added to the Embeat columns:
    has_lyrics    Genius lyrics matched (hitradar.data.lyrics)
    has_midi      MIDI linked from GigaMIDI or Lakh/MSD
    crawl_batch   0 = not crawled; 1 = 2021-25, 2 = 2000-20 (shared container), 3 = 1980-99 (Santiago's container)
    has_audio     the Deezer preview was downloaded (crawl status "done")
    family        broad genre family code (see FAMILY_NAMES; -1 = artist has no tags)
    n_versions    rows sharing the same (lower-cased title, artist): remasters, re-releases, compilations
    primary       True for the most popular version of each (title, artist)

Nothing here is copied into git. The manifest of the merged crawl is `merged/manifest.parquet` in the shared Azure container.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq

from hitradar.analysis import FAMILIES, genre_family
from hitradar.config import load_data_config, repo_path
from hitradar.data.load import load_lyrics, load_midi_track_ids

NUM = ["popularity", "explicit", "artist_idx", "artist_popularity", "artist_genre_idx", "release_year", "duration",
       "time_signature", "tempo", "key", "mode", "danceability", "energy", "loudness", "speechiness", "acousticness",
       "instrumentalness", "liveness", "valence"]
FAMILY_NAMES = [n for n, _ in FAMILIES] + ["other"]
CODE = {n: j for j, n in enumerate(FAMILY_NAMES)} | {"": -1}
CACHE = repo_path("data/processed/analysis/embeat_population.parquet")


def build_population(manifest: str, out: Path = CACHE) -> Path:
    man = pd.read_parquet(manifest, columns=["track_id", "batch", "status"])
    import pyarrow as pa
    man_ids = pa.array(man.track_id.to_numpy())
    man_batch = man.batch.to_numpy().astype(np.int8)
    man_done = man.status.eq("done").to_numpy()
    lyric_ids = load_lyrics(columns=["track_id"])["track_id"].combine_chunks()
    midi_ids = load_midi_track_ids()

    frames = []
    raw = repo_path(load_data_config()["embeat"]["raw_dir"])
    for shard in sorted(Path(raw).glob("data/*.parquet")):
        t = pq.read_table(shard, columns=["track_id", "track_name", "artist_genres"] + NUM)          # 15M rows per shard: one hash build per shard, not per batch
        tid = t["track_id"].combine_chunks()
        df = t.select(NUM).to_pandas()
        df["has_lyrics"] = pc.is_in(tid, value_set=lyric_ids).to_numpy(zero_copy_only=False)
        df["has_midi"] = pc.is_in(tid, value_set=midi_ids).to_numpy(zero_copy_only=False)
        idx = pc.index_in(tid, value_set=man_ids).to_numpy(zero_copy_only=False)
        hit = ~np.isnan(idx)
        k = np.where(hit, idx, 0).astype(int)
        df["crawl_batch"] = np.where(hit, man_batch[k], 0).astype(np.int8)
        df["has_audio"] = hit & man_done[k]
        title = pd.Series(pc.utf8_lower(t["track_name"].combine_chunks()).to_numpy(zero_copy_only=False))
        df["_key"] = pd.util.hash_pandas_object(title, index=False).to_numpy() ^ (df.artist_idx.to_numpy().astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15))
        enc = pc.dictionary_encode(t["artist_genres"].combine_chunks())                       # a few hundred thousand distinct tag lists
        fam = genre_family(pd.Series(enc.dictionary.to_numpy(zero_copy_only=False))).map(CODE).to_numpy()
        codes = enc.indices.fill_null(0).to_numpy()
        df["family"] = np.where(enc.indices.is_null().to_numpy(zero_copy_only=False), -1, fam[codes]).astype(np.int8)
        frames.append(df)
        print("shard done", shard.name, len(df), flush=True)
        del t, tid, title
    P = pd.concat(frames, ignore_index=True)
    del frames

    # versions of the same (title, artist): keep the most popular as primary
    codes, _ = pd.factorize(P.pop("_key"))
    P["n_versions"] = np.bincount(codes)[codes].astype(np.int32)
    order = np.lexsort((-P.popularity.to_numpy(), codes))
    first = np.ones(len(P), bool)
    first[1:] = codes[order][1:] != codes[order][:-1]
    P["primary"] = False
    P.loc[order[first], "primary"] = True
    out.parent.mkdir(parents=True, exist_ok=True)
    P.to_parquet(out, compression="zstd", index=False)
    return out


def load_population(manifest: str | None = None) -> pd.DataFrame:
    if not CACHE.exists():
        if manifest is None:
            raise FileNotFoundError(f"{CACHE} not built yet: pass manifest=<path to merged/manifest.parquet>")
        build_population(manifest)
    return pd.read_parquet(CACHE)


if __name__ == "__main__":
    import sys
    print(build_population(sys.argv[1]))
