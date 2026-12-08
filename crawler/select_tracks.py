#!/usr/bin/env python3
"""Pick the tracks to crawl from the Embeat 45M dataset.

Default: the 100k most popular tracks released 2021 or later that have an ISRC,
one row per ISRC, with obvious remasters/reissues dropped.

Add a second batch (e.g. older songs) to an existing selection:
    python select_tracks.py --append tracks.parquet --batch 2 \
        --min-year 2000 --max-year 2020 --n 100000 --out tracks.parquet
The new batch skips every ISRC and track_id already selected, and the output
holds both batches with a `batch` column (1, 2, ...).

Popularity-balanced sample (songs from every popularity level, not only hits),
for learning what makes a song popular:
    python select_tracks.py --append tracks.parquet --batch 3 --sample balanced \
        --min-year 2015 --max-year 2024 --n 50000 --out tracks.parquet

Every output row also gets `pop_pct_year`: the song's popularity percentile among
ALL Embeat songs released the same year (estimated from a 1% hash sample), so a
2005 song and a 2024 song can be compared fairly.

Needs HF_TOKEN in the environment, and the account must have accepted the
dataset's terms on Hugging Face (it is gated).
"""
import argparse
import os
import time

T0 = time.time()


def step(msg):
    print(f"[select {time.time() - T0:5.0f}s] {msg}", flush=True)
from pathlib import Path

import polars as pl

REPO = "GD-Studio/embeat_45m_spotify_tracks"
REISSUE = r"(?i)\b(remaster(ed)?|deluxe|anniversary|re-?recorded)\b"


def download(data_dir):
    from huggingface_hub import snapshot_download

    snapshot_download(
        REPO,
        repo_type="dataset",
        local_dir=data_dir,
        allow_patterns=["*.parquet"],
        token=os.environ.get("HF_TOKEN"),
    )


def _collect(lf):
    try:
        return lf.collect(engine="streaming")
    except TypeError:  # older polars
        return lf.collect(streaming=True)


def _hash_keep(per_mille, seed=7):
    # deterministic pseudo-random subset: same songs on every run
    return (pl.col("track_id").hash(seed=seed) % 1000) < per_mille


def year_quantiles(data_dir, per_mille=10):
    """Popularity percentiles 0..100 per release year, from a 1% sample of all songs."""
    s = _collect(pl.scan_parquet(f"{data_dir}/**/*.parquet")
                 .filter(_hash_keep(per_mille, seed=11) & pl.col("release_year").is_not_null())
                 .select("release_year", "popularity"))
    return (s.group_by("release_year")
             .agg([pl.col("popularity").quantile(i / 100, interpolation="linear").alias(f"q{i}") for i in range(101)]
                  + [pl.len().alias("n_sampled")])
             .sort("release_year"))


def add_year_percentile(df, quant):
    """pop_pct_year in [0, 1]: where the song ranks among same-year songs (mid-rank for ties)."""
    import numpy as np
    qcols = [f"q{i}" for i in range(101)]
    table = {r["release_year"]: np.array([r[c] for c in qcols], dtype=float) for r in quant.iter_rows(named=True)}
    pct = []
    for y, p in zip(df["release_year"].to_list(), df["popularity"].to_list()):
        q = table.get(y)
        if q is None or p is None:
            pct.append(None)
            continue
        lo, hi = np.searchsorted(q, p, side="left"), np.searchsorted(q, p, side="right")
        pct.append(float((lo + hi - 1) / 2) / 100)     # mid-rank: ties (e.g. many 0-play songs) share the middle
    return df.with_columns(pl.Series("pop_pct_year", pct, dtype=pl.Float64).clip(0, 1))


def read_ids(path):
    """track_ids from a .csv or .parquet file with a track_id column (other columns are ignored)."""
    df = pl.read_parquet(path) if str(path).endswith(".parquet") else pl.read_csv(path, infer_schema_length=0)
    if "track_id" not in df.columns:
        raise SystemExit(f"{path} needs a track_id column; it has {df.columns}")
    return df["track_id"].drop_nulls().cast(pl.Utf8).str.strip_chars().unique()


LIGHT = ["track_id", "isrc", "release_year", "popularity"]


def select(data_dir, out, n=100_000, min_year=2021, max_year=None, append=None, batch=1,
           sample="top", keep_per_mille=50, ids=None, max_pct=0.3):
    existing = None
    if append:
        existing = pl.read_parquet(append)
        if "batch" not in existing.columns:
            existing = existing.with_columns(pl.lit(1, dtype=pl.Int32).alias("batch"))
        if batch in set(existing["batch"].to_list()):
            raise SystemExit(f"batch {batch} is already in {append}; pick a new --batch number")

    valid_isrc = pl.col("isrc").is_not_null() & (pl.col("isrc").str.len_chars() == 12)
    files = sorted(str(f) for f in Path(data_dir).rglob("*.parquet")) or [f"{data_dir}/**/*.parquet"]
    wanted = read_ids(ids) if ids is not None else None
    if wanted is not None:
        print(f"{ids}: {wanted.len():,} track_ids requested")

    def make_lf(src):
        if wanted is not None:
            # an explicit list (e.g. songs that have a MIDI file): any year, remasters allowed
            out = pl.scan_parquet(src).filter(pl.col("track_id").is_in(wanted.implode()) & valid_isrc)
        else:
            year = pl.col("release_year") >= min_year
            if max_year is not None:
                year = year & (pl.col("release_year") <= max_year)
            out = pl.scan_parquet(src).filter(
                year
                & valid_isrc
                & ~pl.col("track_name").str.contains(REISSUE)
                & ~pl.col("album_name").str.contains(REISSUE)
            )
        if existing is not None:   # never re-select a recording we already have
            out = out.filter(~pl.col("isrc").is_in(existing["isrc"].implode())
                             & ~pl.col("track_id").is_in(existing["track_id"].implode()))
        return out

    def each_file(fn):
        # one input file at a time keeps peak memory to a single file's worth
        parts = []
        for i, f in enumerate(files, 1):
            parts.append(_collect(fn(make_lf(f))))
            step(f"  file {i}/{len(files)} done")
        return pl.concat(parts, how="vertical_relaxed")

    lf = make_lf(f"{data_dir}/**/*.parquet")
    if ids is not None:
        df = (_collect(lf).sort("track_id").unique(subset="isrc", keep="first", maintain_order=True)
                .with_columns(pl.lit(batch, dtype=pl.Int32).alias("batch")))
    elif sample in ("balanced", "unpopular"):
        # Pick from a hash subset using only 4 light columns (the container has 4 GB of RAM;
        # all 34 columns of millions of rows would not fit), then fetch full rows for the picks.
        step("scanning all songs for the candidate pool (the slow part: several minutes)...")
        pool = each_file(lambda x: x.filter(_hash_keep(keep_per_mille)).select(LIGHT))
        step(f"candidate pool: {pool.height:,} songs")
        pool = (pool.sort("track_id").unique(subset="isrc", keep="first", maintain_order=True)
                    .with_columns(pl.col("track_id").hash(seed=3).alias("_h")))
        if sample == "balanced":
            # equal numbers of songs from every (year, popularity decile) cell; deciles are within each year
            pool = pool.with_columns(((pl.col("popularity").rank("ordinal").over("release_year") - 1)
                                      / pl.len().over("release_year") * 10).floor().clip(0, 9)
                                     .cast(pl.Int8).alias("cell"))
            per = max(1, -(-n // (pool["release_year"].n_unique() * 10)))      # ceiling division
            keys = ["release_year", "cell"]
        else:
            # only songs in the bottom max_pct of their own release year, spread evenly over years
            step("popularity cut points per year...")
            quant = year_quantiles(data_dir)
            step("placing each candidate within its year...")
            pool = add_year_percentile(pool, quant).filter(pl.col("pop_pct_year") <= max_pct)
            print(f"songs at or below the {max_pct:.0%} popularity mark of their year in the pool: {pool.height:,}")
            per = max(1, -(-n // max(1, pool["release_year"].n_unique())))
            keys = ["release_year"]
        picked = (pool.sort("_h").group_by(keys, maintain_order=True).head(per)
                      .sort("_h").head(n)["track_id"])
        step(f"fetching full rows for {picked.len():,} picked songs (another scan)...")
        df = (each_file(lambda x: x.filter(pl.col("track_id").is_in(picked.implode())))
                .sort("track_id").unique(subset="track_id", keep="first", maintain_order=True)
                .with_columns(pl.lit(batch, dtype=pl.Int32).alias("batch")))
    else:
        # top_k keeps memory small (no full sort of millions of rows); take extra
        # rows so we still have n after removing duplicate ISRCs.
        df = _collect(lf.top_k(int(n * 1.5), by="popularity"))
        df = (
            df.sort(["popularity", "track_id"], descending=[True, False])
            .unique(subset="isrc", keep="first", maintain_order=True)
            .head(n)
            .with_columns(pl.lit(batch, dtype=pl.Int32).alias("batch"))
        )

    new = df
    if existing is not None:
        existing = existing.drop([c for c in ("pop_pct_year",) if c in existing.columns])
        df = pl.concat([existing, df.select(existing.columns)], how="vertical_relaxed")
    step("writing tracks.parquet...")
    if sample != "unpopular" or ids is not None:
        quant = year_quantiles(data_dir)
    quant.write_parquet(Path(out).with_name("year_popularity_quantiles.parquet"))
    df = add_year_percentile(df, quant)
    new = add_year_percentile(new, quant)
    df.write_parquet(out)

    lines = [
        f"batch {batch}: selected {new.height:,} new tracks; {out} now holds {df.height:,}",
        f"batch {batch} popularity range: {new['popularity'].max():.2f} .. {new['popularity'].min():.2f}",
        f"batch {batch} release years: {dict(new['release_year'].value_counts(sort=True).iter_rows())}",
        f"batch {batch} share with null tempo: {new['tempo'].is_null().mean():.1%}",
        f"batch {batch} popularity percentile within year: median {new['pop_pct_year'].median():.2f}, "
        f"deciles {[round(float(new['pop_pct_year'].quantile(q)), 2) for q in (0.1, 0.5, 0.9)]}",
    ]
    print("\n".join(lines))
    return lines


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=100_000)
    p.add_argument("--min-year", type=int, default=2021)
    p.add_argument("--max-year", type=int, default=None)
    p.add_argument("--append", default=None, help="existing tracks.parquet to add a batch to")
    p.add_argument("--batch", type=int, default=1)
    p.add_argument("--sample", choices=["top", "balanced", "unpopular"], default="top",
                   help="top: most popular songs; balanced: equal songs per year x popularity decile; "
                        "unpopular: only songs in the bottom --max-pct of their year")
    p.add_argument("--max-pct", type=float, default=0.3,
                   help="for --sample unpopular: highest within-year popularity percentile to take")
    p.add_argument("--out", default="tracks.parquet")
    p.add_argument("--data-dir", default="embeat_raw")
    p.add_argument("--ids", default=None,
                   help="csv/parquet with a track_id column: select exactly these songs (any year)")
    a = p.parse_args()
    step("checking the embeat download...")
    download(a.data_dir)
    select(a.data_dir, a.out, a.n, a.min_year, a.max_year, a.append, a.batch, a.sample, ids=a.ids,
           max_pct=a.max_pct)


if __name__ == "__main__":
    main()
