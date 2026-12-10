"""Attach Genius lyrics to embeat tracks.

Match rule: exact match on normalized title AND normalized artist. Title alone
gives many false matches (e.g. "Sympathy" by Vampire Weekend vs "Sympathy" by
Acoustic Heartstrings).

Output: data/processed/lyrics.parquet, one row per matched embeat track:
    track_id, genius_title, genius_artist, genius_year, genius_tag, lyrics

Run:  python -m hitradar.data.lyrics
"""

import glob
from collections import defaultdict

import pyarrow as pa
import pyarrow.parquet as pq

from hitradar.config import load_data_config, repo_path
from hitradar.data.load import load_embeat
from hitradar.data.normalize import normalize_text


def match_key(title, artist) -> str | None:
    """Normalized 'title|artist', or None if either part is empty."""
    t, a = normalize_text(title), normalize_text(artist)
    return f"{t}|{a}" if t and a else None


def build_index(rows) -> dict[str, tuple[int, int]]:
    """Map match key -> (shard_no, row_no). The first occurrence wins."""
    index: dict[str, tuple[int, int]] = {}
    for shard_no, row_no, title, artist in rows:
        key = match_key(title, artist)
        if key is not None and key not in index:
            index[key] = (shard_no, row_no)
    return index


def _genius_rows(files):
    for shard_no, path in enumerate(files):
        t = pq.read_table(path, columns=["title", "artist"])
        titles, artists = t["title"].to_pylist(), t["artist"].to_pylist()
        for row_no, (title, artist) in enumerate(zip(titles, artists)):
            yield shard_no, row_no, title, artist


def _match_embeat(index, embeat):
    matches = []  # (track_id, shard_no, row_no)
    checked = 0
    for batch in embeat.to_batches(columns=["track_id", "track_name", "artist_name"],
                                   batch_size=1_000_000):
        ids = batch.column("track_id").to_pylist()
        names = batch.column("track_name").to_pylist()
        artists = batch.column("artist_name").to_pylist()
        for tid, name, artist in zip(ids, names, artists):
            hit = index.get(match_key(name, artist))
            if hit is not None:
                matches.append((tid, *hit))
        checked += batch.num_rows
    return matches, checked


def _fetch_lyrics(files, matches) -> pa.Table:
    by_shard = defaultdict(list)
    for tid, shard_no, row_no in matches:
        by_shard[shard_no].append((row_no, tid))
    parts = []
    for shard_no, pairs in sorted(by_shard.items()):
        t = pq.read_table(files[shard_no], columns=["title", "artist", "year", "tag", "lyrics"])
        t = t.take([r for r, _ in pairs])
        t = t.rename_columns(["genius_title", "genius_artist", "genius_year", "genius_tag", "lyrics"])
        parts.append(t.append_column("track_id", pa.array([tid for _, tid in pairs])))
    return pa.concat_tables(parts).select(
        ["track_id", "genius_title", "genius_artist", "genius_year", "genius_tag", "lyrics"])


def build_lyrics() -> pa.Table:
    cfg = load_data_config()["genius"]
    files = sorted(glob.glob(str(repo_path(cfg["raw_dir"]) / "data" / "*.parquet")))
    if not files:
        raise FileNotFoundError(f"No parquet files in {cfg['raw_dir']}. Run: python -m hitradar.data.download genius")

    index = build_index(_genius_rows(files))
    print(f"genius keys: {len(index):,}")
    matches, checked = _match_embeat(index, load_embeat())
    print(f"embeat tracks checked: {checked:,}; matched: {len(matches):,} ({len(matches) / checked:.2%})")

    table = _fetch_lyrics(files, matches)
    out = repo_path(cfg["output"])
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, out)
    print(f"Wrote {table.num_rows:,} rows to {out}")
    return table


if __name__ == "__main__":
    build_lyrics()
