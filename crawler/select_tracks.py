#!/usr/bin/env python3
"""Pick the tracks to crawl from the Embeat 45M dataset.

Default: the 100k most popular tracks released 2021 or later that have an ISRC,
one row per ISRC, with obvious remasters/reissues dropped.

Needs HF_TOKEN in the environment, and the account must have accepted the
dataset's terms on Hugging Face (it is gated).

    python select_tracks.py --n 100000 --min-year 2021 --out tracks.parquet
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


def select(data_dir, out, n=100_000, min_year=2021):
    # Files are sorted by popularity desc; unique(keep first) keeps the most
    # popular version of each recording.
    df = (
        pl.scan_parquet(f"{data_dir}/**/*.parquet")
        .filter(
            (pl.col("release_year") >= min_year)
            & pl.col("isrc").is_not_null()
            & (pl.col("isrc").str.len_chars() == 12)
            & ~pl.col("track_name").str.contains(REISSUE)
            & ~pl.col("album_name").str.contains(REISSUE)
        )
        # top_k keeps memory small (no full sort of millions of rows); take
        # extra rows so we still have n after removing duplicate ISRCs.
        .top_k(int(n * 1.5), by="popularity")
    )
    try:
        df = df.collect(engine="streaming")
    except TypeError:  # older polars
        df = df.collect(streaming=True)
    df = (
        df.sort(["popularity", "track_id"], descending=[True, False])
        .unique(subset="isrc", keep="first", maintain_order=True)
        .head(n)
    )
    df.write_parquet(out)

    lines = [
        f"wrote {df.height:,} tracks to {out}",
        f"popularity range: {df['popularity'].max():.2f} .. {df['popularity'].min():.2f}",
        f"release years: {dict(df['release_year'].value_counts(sort=True).iter_rows())}",
        f"share with null tempo: {df['tempo'].is_null().mean():.1%}",
    ]
    print("\n".join(lines))
    return lines


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=100_000)
    p.add_argument("--min-year", type=int, default=2021)
    p.add_argument("--out", default="tracks.parquet")
    p.add_argument("--data-dir", default="embeat_raw")
    a = p.parse_args()
    download(a.data_dir)
    select(a.data_dir, a.out, a.n, a.min_year)


if __name__ == "__main__":
    main()
