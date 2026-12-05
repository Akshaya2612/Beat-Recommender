"""Link embeat tracks to MIDI files through the Million Song Dataset (MSD) and the
Lakh MIDI Dataset (LMD).

Two hops, both fuzzy:
1. embeat track -> MSD song: exact match on normalized title and artist (the same rule as lyrics).
2. MSD song -> LMD-matched MIDI: LMD's own match score. The best-scoring file is kept per song.

A 200-link check (README) put the link quality at about 95%, with most errors coming from
versions or songs with the same title. Treat these as a lower-confidence source than GigaMIDI.

Output: data/processed/msd_matches.parquet, one row per embeat track (best link kept):
    track_id, msd_track_id, msd_title, msd_artist, md5, lmd_score, match_level

Usage:
    python -m hitradar.data.msd download     # ~2.2 GB: MSD metadata, match scores, LMD archive
    python -m hitradar.data.msd              # build the links
"""

import json
import sqlite3
import sys
import urllib.request
from collections import defaultdict
from collections.abc import Iterable

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from hitradar.config import load_data_config, repo_path
from hitradar.data.load import load_embeat
from hitradar.data.lyrics import match_key

MATCH_LEVEL = "msd title+artist"


def _progress(name: str):
    """urlretrieve reporthook: prints a percentage every 5%, or MB when the size is unknown."""
    last = [-5]

    def hook(blocks: int, block_size: int, total: int) -> None:
        done = blocks * block_size
        if total <= 0:
            print(f"\r  {name}: {done / 1e6:,.0f} MB", end="", flush=True)
            return
        pct = min(100, done * 100 // total)
        if pct >= last[0] + 5 or pct == 100:
            last[0] = pct
            print(f"\r  {name}: {pct}% of {total / 1e6:,.0f} MB", end="", flush=True)
    return hook


def download_msd() -> None:
    cfg = load_data_config()["msd"]
    local = repo_path(cfg["raw_dir"])
    local.mkdir(parents=True, exist_ok=True)
    for name, url in cfg["files"].items():
        dest = local / name
        if dest.exists():
            print(f"{name} already downloaded; skipping")
            continue
        print(f"Downloading {name} ...")
        tmp = dest.with_name(dest.name + ".part")  # rename only when complete
        urllib.request.urlretrieve(url, tmp, reporthook=_progress(name))
        print()
        tmp.replace(dest)


def msd_index(rows: Iterable[tuple[str, str, str]]) -> dict[str, list[str]]:
    """rows: (msd_track_id, title, artist). Returns normalized 'title|artist' -> MSD track ids."""
    index: dict[str, list[str]] = defaultdict(list)
    for msd_id, title, artist in rows:
        key = match_key(title, artist)
        if key is not None:
            index[key].append(msd_id)
    return index


def lmd_best_midi(scores: dict) -> dict[str, tuple[str, float]]:
    """scores: msd_track_id -> {md5: score}. Returns msd_track_id -> (best md5, score)."""
    best: dict[str, tuple[str, float]] = {}
    for msd_id, by_md5 in scores.items():
        for md5, score in by_md5.items():
            if msd_id not in best or score > best[msd_id][1]:
                best[msd_id] = (md5, score)
    return best


def match_tracks(index: dict[str, list[str]], rows: Iterable[tuple[str, str, str]]) -> list[tuple[str, str]]:
    """rows: (track_id, track_name, artist_name). Returns (track_id, msd_track_id) pairs."""
    return [(tid, msd_id)
            for tid, name, artist in rows
            for msd_id in index.get(match_key(name, artist), ())]


def build_msd_matches() -> pd.DataFrame:
    cfg = load_data_config()["msd"]
    raw = repo_path(cfg["raw_dir"])
    with open(raw / "match_scores.json", encoding="utf-8") as f:
        lmd = lmd_best_midi(json.load(f))

    con = sqlite3.connect(raw / "track_metadata.db")
    index = msd_index(con.execute("SELECT track_id, title, artist_name FROM songs"))

    embeat = load_embeat()
    pairs = []
    scanned = 0
    print("Matching embeat tracks to MSD songs (this takes a few minutes)...")
    for batch in embeat.to_batches(columns=["track_id", "track_name", "artist_name"],
                                   batch_size=1_000_000):
        scanned += batch.num_rows
        print(f"\r  scanned {scanned:,} embeat rows", end="", flush=True)
        rows = zip(batch.column("track_id").to_pylist(),
                   batch.column("track_name").to_pylist(),
                   batch.column("artist_name").to_pylist())
        pairs.extend(match_tracks(index, rows))

    print()
    links = pd.DataFrame(pairs, columns=["track_id", "msd_track_id"]).drop_duplicates()
    links = links[links["msd_track_id"].isin(list(lmd))].copy()
    links["md5"] = links["msd_track_id"].map(lambda m: lmd[m][0])
    links["lmd_score"] = links["msd_track_id"].map(lambda m: lmd[m][1])
    best = (links.sort_values("lmd_score", ascending=False)
            .drop_duplicates("track_id")
            .reset_index(drop=True))

    wanted = set(best["msd_track_id"])
    names = {tid: (t, a) for tid, t, a in con.execute(
        "SELECT track_id, title, artist_name FROM songs") if tid in wanted}
    best["msd_title"] = best["msd_track_id"].map(lambda m: names[m][0])
    best["msd_artist"] = best["msd_track_id"].map(lambda m: names[m][1])
    best["match_level"] = MATCH_LEVEL
    best = best[["track_id", "msd_track_id", "msd_title", "msd_artist", "md5", "lmd_score", "match_level"]]

    out = repo_path(cfg["output"])
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pandas(best, preserve_index=False), out)
    print(f"Wrote {len(best):,} tracks to {out}")
    return best


if __name__ == "__main__":
    if sys.argv[1:] == ["download"]:
        download_msd()
    else:
        build_msd_matches()
