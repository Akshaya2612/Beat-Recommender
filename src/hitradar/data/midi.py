"""Link embeat tracks to GigaMIDI MIDI files by Spotify ID.

GigaMIDI's `audio_text_matches_sid` (in the metadata CSV) holds Spotify IDs that
a model matched to each MIDI file. The match is automatic, so each link gets a
confidence level:

- "title+artist": normalized MIDI title and artist equal the embeat track's (higher confidence)
- "id only": the Spotify ID matches, but the title or artist differ. These are often
  covers, karaoke versions or other performances of the same piece, and sometimes
  the wrong recording.

Output: data/processed/midi_matches.parquet, one row per embeat track (best link kept):
    track_id, track_name, artist_name, md5, midi_title, midi_artist, midi_score, match_level

Run:  python -m hitradar.data.midi
"""

import glob
import re

import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

from hitradar.config import load_data_config, repo_path
from hitradar.data.load import load_embeat
from hitradar.data.normalize import normalize_text

SPOTIFY_ID = re.compile(r"[A-Za-z0-9]{22}")


def parse_spotify_ids(text) -> list[str]:
    if not isinstance(text, str):
        return []
    return SPOTIFY_ID.findall(text)


def match_level(midi_title, midi_artist, track_name, artist_name) -> str:
    same = (normalize_text(midi_title) == normalize_text(track_name)
            and normalize_text(midi_artist) == normalize_text(artist_name))
    return "title+artist" if same else "id only"


def build_links(csv: pd.DataFrame, track_ids: set[str]) -> pd.DataFrame:
    """One row per (Spotify ID, MIDI file) pair whose ID is an embeat track."""
    rows = []
    for md5, title, artist, sids, score in zip(
            csv["md5"], csv["title"], csv["artist"],
            csv["audio_text_matches_sid"], csv["audio_text_matches_score"]):
        for sid in parse_spotify_ids(sids):
            if sid in track_ids:
                rows.append((sid, md5, title, artist, score))
    return pd.DataFrame(rows, columns=["track_id", "md5", "midi_title", "midi_artist", "midi_score"])


def build_midi_matches() -> pd.DataFrame:
    cfg = load_data_config()["gigamidi"]
    csv_files = glob.glob(str(repo_path(cfg["raw_dir"]) / "*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSV in {cfg['raw_dir']}. Run: python -m hitradar.data.download gigamidi")
    csv = pd.read_csv(csv_files[0], usecols=["md5", "title", "artist",
                                             "audio_text_matches_sid", "audio_text_matches_score"],
                      dtype=str).assign(audio_text_matches_score=lambda d: d["audio_text_matches_score"].astype(float))

    all_ids = {sid for s in csv["audio_text_matches_sid"] for sid in parse_spotify_ids(s)}
    emb = load_embeat().to_table(
        columns=["track_id", "track_name", "artist_name"],
        filter=pc.field("track_id").isin(pa.array(sorted(all_ids), type=pa.string())),
    ).to_pandas()
    links = build_links(csv, set(emb["track_id"]))
    links = links.merge(emb, on="track_id")
    links["match_level"] = [match_level(*r) for r in zip(links["midi_title"], links["midi_artist"],
                                                         links["track_name"], links["artist_name"])]
    links["rank"] = links["match_level"].map({"title+artist": 0, "id only": 1})
    best = (links.sort_values(["track_id", "rank", "midi_score"], ascending=[True, True, False])
            .drop_duplicates("track_id")
            .drop(columns="rank")
            .reset_index(drop=True))

    out = repo_path(cfg["output"])
    out.parent.mkdir(parents=True, exist_ok=True)
    best.to_parquet(out, index=False)
    print(f"Wrote {len(best):,} tracks to {out}")
    print(best["match_level"].value_counts().to_string())
    return best


def find_midi_bytes(md5: str) -> bytes | None:
    """Return the raw MIDI bytes for an md5, or None. Scans the parquet shards."""
    cfg = load_data_config()["gigamidi"]
    for path in sorted(glob.glob(str(repo_path(cfg["raw_dir"]) / "v2.0.0" / "*" / "*.parquet"))):
        md5s = pq.read_table(path, columns=["md5"])["md5"].to_pylist()
        if md5 in md5s:
            idx = md5s.index(md5)
            return pq.read_table(path, columns=["music"])["music"][idx].as_py()
    return None


if __name__ == "__main__":
    build_midi_matches()
