"""What's in the manifest: songs per batch and crawl status, and how many less popular songs have audio.

    python crawler/report.py manifest.parquet [--max-pct 0.3]

"Less popular" = pop_pct_year at or below --max-pct (popularity percentile within the song's own
release year). Only songs with status "done" have a preview, so only those count for training.
"""
import argparse

import polars as pl


def report(path, max_pct=0.3):
    m = pl.read_parquet(path)
    if "batch" not in m.columns:
        m = m.with_columns(pl.lit(1, dtype=pl.Int32).alias("batch"))
    if "status" not in m.columns:
        m = m.with_columns(pl.lit("pending").alias("status"))
    m = m.with_columns(pl.col("status").fill_null("pending"))
    out = []
    pd = pl.Config(tbl_rows=40, tbl_cols=12, tbl_width_chars=140)
    with pd:
        by = (m.group_by("batch", "status").len().pivot(on="status", index="batch", values="len")
               .fill_null(0).sort("batch"))
        print("songs per batch and crawl status:")
        print(by)
        out.append(by)
        if "pop_pct_year" not in m.columns or m["pop_pct_year"].null_count() == m.height:
            print("\nno pop_pct_year yet: it's added when a balanced/unpopular batch is selected")
            return out
        b = (m.with_columns((pl.col("pop_pct_year") * 10).floor().clip(0, 9).cast(pl.Int8).alias("decile"))
              .group_by("decile")
              .agg(pl.len().alias("selected"), (pl.col("status") == "done").sum().alias("with_audio"))
              .with_columns((pl.col("with_audio") / pl.col("selected")).round(2).alias("coverage"))
              .sort("decile"))
        print("\nall batches, by popularity decile within year (0 = least popular, 9 = most):")
        print(b)
        out.append(b)
        low = m.filter(pl.col("pop_pct_year") <= max_pct)
        done = int((low["status"] == "done").sum())
        cov = done / max(1, low.height)
        print(f"\nless popular (bottom {max_pct:.0%} of their year): {low.height:,} selected, "
              f"{done:,} with audio (coverage {cov:.0%})")
        print("why the others have no audio:",
              dict(low.filter(pl.col("status") != "done")["status"].value_counts(sort=True).iter_rows()))
        print(f"to get 15,000 with audio from a new unpopular batch, select about "
              f"{int(-(-max(0, 15000 - done) // max(cov, 0.05)) // 1000 + 1) * 1000:,} songs (N_TRACKS)")
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("manifest")
    p.add_argument("--max-pct", type=float, default=0.3)
    a = p.parse_args()
    report(a.manifest, a.max_pct)
