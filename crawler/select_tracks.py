#!/usr/bin/env python3
"""Pick the tracks to crawl from the Embeat 45M dataset.

Default: the 100k most popular tracks released 2021 or later that have an ISRC,
one row per ISRC, with obvious remasters/reissues dropped.

Add a second batch (e.g. older songs) to an existing selection:
    python select_tracks.py --append tracks.parquet --batch 2 \
        --min-year 2000 --max-year 2020 --n 100000 --out tracks.parquet
The new batch skips every ISRC and track_id already selected, and the output
holds both batches with a `batch` column (1, 2, ...).

Needs HF_TOKEN in the environment, and the account must have accepted the
dataset's terms on Hugging Face (it is gated).
"""
import argparse
import os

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


def select(data_dir, out, n=100_000, min_year=2021, max_year=None, append=None, batch=1):
    existing = None
    if append:
        existing = pl.read_parquet(append)
        if "batch" not in existing.columns:
            existing = existing.with_columns(pl.lit(1, dtype=pl.Int32).alias("batch"))
        if batch in set(existing["batch"].to_list()):
            raise SystemExit(f"batch {batch} is already in {append}; pick a new --batch number")

    year = pl.col("release_year") >= min_year
    if max_year is not None:
        year = year & (pl.col("release_year") <= max_year)
    lf = (
        pl.scan_parquet(f"{data_dir}/**/*.parquet")
        .filter(
            year
            & pl.col("isrc").is_not_null()
            & (pl.col("isrc").str.len_chars() == 12)
            & ~pl.col("track_name").str.contains(REISSUE)
            & ~pl.col("album_name").str.contains(REISSUE)
        )
    )
    if existing is not None:   # never re-select a recording we already have
        lf = lf.filter(~pl.col("isrc").is_in(existing["isrc"].implode())
                       & ~pl.col("track_id").is_in(existing["track_id"].implode()))
    # top_k keeps memory small (no full sort of millions of rows); take extra
    # rows so we still have n after removing duplicate ISRCs.
    lf = lf.top_k(int(n * 1.5), by="popularity")
    try:
        df = lf.collect(engine="streaming")
    except TypeError:  # older polars
        df = lf.collect(streaming=True)
    df = (
        df.sort(["popularity", "track_id"], descending=[True, False])
        .unique(subset="isrc", keep="first", maintain_order=True)
        .head(n)
        .with_columns(pl.lit(batch, dtype=pl.Int32).alias("batch"))
    )

    new = df
    if existing is not None:
        df = pl.concat([existing, df.select(existing.columns)], how="vertical_relaxed")
    df.write_parquet(out)

    lines = [
        f"batch {batch}: selected {new.height:,} new tracks; {out} now holds {df.height:,}",
        f"batch {batch} popularity range: {new['popularity'].max():.2f} .. {new['popularity'].min():.2f}",
        f"batch {batch} release years: {dict(new['release_year'].value_counts(sort=True).iter_rows())}",
        f"batch {batch} share with null tempo: {new['tempo'].is_null().mean():.1%}",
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
    p.add_argument("--out", default="tracks.parquet")
    p.add_argument("--data-dir", default="embeat_raw")
    a = p.parse_args()
    download(a.data_dir)
    select(a.data_dir, a.out, a.n, a.min_year, a.max_year, a.append, a.batch)


if __name__ == "__main__":
    main()
