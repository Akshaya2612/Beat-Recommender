"""Compare beat info read from Deezer preview audio with the real MIDI of the same song.

Only tracks that have BOTH a preview and a MIDI link are used (--scope title_artist: GigaMIDI title+artist only).
Per track: tempo, drum pattern (kick / hat on a 16-step bar grid) and pitch classes (notes).
Baseline: the same audio scored against the MIDI of OTHER tracks, to show what chance looks like.

Needs: manifest.parquet (crawl, from Azure), data/processed/midi_matches.parquet, GigaMIDI shards,
and AZURE_STORAGE_CONNECTION_STRING in the environment (to download the previews).
Previews that live in another account (e.g. the merged 2000-2025 crawl) can be read with `az login` access
by setting AZURE_ACCOUNT_URL=https://<account>.blob.core.windows.net instead of the connection string.
Previews are copyrighted: they go to data/interim (git-ignored), never commit them.

Run:  python -m hitradar.audio_vs_midi --manifest path/to/manifest.parquet
"""

import argparse
import glob
import io
import os
from pathlib import Path

import librosa
import numpy as np
import pandas as pd
import pretty_midi
import pyarrow.compute as pc
import pyarrow.parquet as pq

from hitradar.config import load_data_config, repo_path

KICK, SNARE, HAT = {35, 36}, {38, 40}, {42, 44, 46}
STEPS = 16


def midi_bytes(md5s: set[str]) -> dict[str, bytes]:
    """Raw MIDI bytes for the given md5s, scanning every GigaMIDI shard once."""
    out = {}
    raw = repo_path(load_data_config()["gigamidi"]["raw_dir"])
    for path in sorted(glob.glob(str(raw / "v2.0.0" / "*" / "*.parquet"))):
        t = pq.read_table(path, columns=["md5", "music"], filters=[("md5", "in", list(md5s))])
        out.update(zip(t["md5"].to_pylist(), t["music"].to_pylist()))
    return out


def lmd_bytes(md5s: set[str]) -> dict[str, bytes]:
    """Raw MIDI bytes of Lakh (MSD-linked) files, streaming the 1.5 GB tar once."""
    import tarfile
    tar_path = repo_path(load_data_config()["msd"]["raw_dir"]) / "lmd_matched.tar.gz"
    out = {}
    with tarfile.open(tar_path, "r|gz") as tar:
        for mem in tar:
            md5 = Path(mem.name).stem
            if mem.isfile() and md5 in md5s and md5 not in out:
                out[md5] = tar.extractfile(mem).read()
                if len(out) == len(md5s):
                    break
    return out


def _grid(beat_pos: np.ndarray, w: np.ndarray | None = None) -> np.ndarray:
    """16-step histogram of positions given in beats (4 beats = one bar), unit norm."""
    h = np.bincount((np.round(beat_pos * 4) % STEPS).astype(int), weights=w, minlength=STEPS).astype(float)
    return h / (np.linalg.norm(h) or 1.0)


def midi_features(data: bytes) -> dict | None:
    try:
        pm = pretty_midi.PrettyMIDI(io.BytesIO(data))
    except Exception:
        return None
    times, tempi = pm.get_tempo_changes()
    dur = np.diff(np.append(times, max(pm.get_end_time(), times[-1] + 1)))
    tempo = float(np.average(tempi, weights=dur))
    res = pm.resolution
    pos = lambda notes: np.array([pm.time_to_tick(n.start) / res for n in notes])
    drums = [n for i in pm.instruments if i.is_drum for n in i.notes]
    pitched = [n for i in pm.instruments if not i.is_drum for n in i.notes]
    pc_hist = np.zeros(12)
    for n in pitched:
        pc_hist[n.pitch % 12] += n.end - n.start
    return {
        "midi_tempo": tempo, "midi_tempo_changes": len(tempi),
        "midi_n_drum_hits": len(drums), "midi_n_notes": len(pitched),
        "kick": _grid(pos([n for n in drums if n.pitch in KICK])) if drums else None,
        "hat": _grid(pos([n for n in drums if n.pitch in HAT | SNARE])) if drums else None,
        "chroma": pc_hist / (np.linalg.norm(pc_hist) or 1.0),
    }


def audio_features(path: str, midi_tempo: float) -> dict:
    y, sr = librosa.load(path, sr=22050, mono=True)
    hop = 512
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop)
    tempo = float(np.atleast_1d(tempo)[0])
    # audio tempo may sit an octave away from the MIDI one: rescale the beat grid, not the score
    k = round(np.log2(midi_tempo / tempo)) if tempo > 0 else 0
    S = np.abs(librosa.stft(y, hop_length=hop))
    f = librosa.fft_frequencies(sr=sr)
    flux = lambda band: np.maximum(np.diff(S[band].sum(0), prepend=0), 0)
    low, high = flux(f < 150), flux(f > 5000)
    frames = np.arange(S.shape[1])
    grid = {}
    if len(beats) > 4:
        bp = np.interp(frames, beats, np.arange(len(beats))) * 2.0 ** k  # position in (corrected) beats
        grid = {"kick": _grid(bp, low), "hat": _grid(bp, high)}
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr).mean(1)
    return {"audio_tempo": tempo, "octave_k": int(k), "chroma": chroma / np.linalg.norm(chroma), **grid}


def pattern_sim(a: dict, m: dict) -> float:
    """Kick+hat cosine similarity, best of the 4 beat shifts (the audio bar start is unknown)."""
    if "kick" not in a or m["kick"] is None:
        return np.nan
    best = -1.0
    for s in range(0, STEPS, 4):
        v = (a["kick"] @ np.roll(m["kick"], s) + a["hat"] @ np.roll(m["hat"], s)) / 2
        best = max(best, v)
    return float(best)


def pick_links(scope: str) -> pd.DataFrame:
    """One MIDI per track: GigaMIDI title+artist > GigaMIDI id only > Lakh/MSD."""
    g = pd.read_parquet(repo_path(load_data_config()["gigamidi"]["output"]))
    g = g.assign(source="gigamidi", level=g.match_level)[["track_id", "md5", "source", "level"]]
    if scope == "title_artist":
        return g[g.level == "title+artist"]
    s = pd.read_parquet(repo_path(load_data_config()["msd"]["output"]))
    s = s.assign(source="lmd", level="msd " + s.match_level.astype(str))[["track_id", "md5", "source", "level"]]
    rank = {"title+artist": 0, "id only": 1}
    both = pd.concat([g, s])
    both["r"] = both.level.map(rank).fillna(2)
    return both.sort_values("r").drop_duplicates("track_id").drop(columns="r")


def container():
    from azure.storage.blob import BlobServiceClient
    name = os.environ.get("AZURE_CONTAINER", "deezer")
    if url := os.environ.get("AZURE_ACCOUNT_URL"):
        from azure.identity import AzureCliCredential
        return BlobServiceClient(url, credential=AzureCliCredential()).get_container_client(name)
    return BlobServiceClient.from_connection_string(os.environ["AZURE_STORAGE_CONNECTION_STRING"]).get_container_client(name)


def run(manifest: str, scope: str = "all", n_baseline: int = 5, exclude: str | None = None) -> pd.DataFrame:
    m = pd.read_parquet(manifest)
    m = m[m.status == "done"]
    df = m.merge(pick_links(scope), on="track_id")
    if exclude:  # tracks already scored in an earlier run
        df = df[~df.track_id.isin(pd.read_parquet(exclude, columns=["track_id"]).track_id)]
    print(f"{len(df)} tracks with preview + MIDI ({scope}): {df.groupby(['source', 'level']).size().to_dict()}")

    cache = Path(repo_path("data/interim/audio_vs_midi_previews"))
    cache.mkdir(parents=True, exist_ok=True)
    cont = container()
    for tid, bp in zip(df.track_id, df.blob_path):
        f = cache / f"{tid}.mp3"
        if not f.exists():
            f.write_bytes(cont.download_blob(bp).readall())

    blobs = {("gigamidi", k): v for k, v in midi_bytes(set(df[df.source == "gigamidi"].md5)).items()}
    if (df.source == "lmd").any():
        blobs |= {("lmd", k): v for k, v in lmd_bytes(set(df[df.source == "lmd"].md5)).items()}
    print(f"MIDI bytes found: {len(blobs)}")
    mf = {k: midi_features(b) for k, b in blobs.items()}
    rows, keep = [], []
    for r in df.itertuples():
        mid = mf.get((r.source, r.md5))
        if mid is None:
            continue
        try:
            a = audio_features(str(cache / f"{r.track_id}.mp3"), mid["midi_tempo"])
        except Exception as e:
            print("audio failed", r.track_id, e)
            continue
        keep.append((a, mid))
        rows.append({"track_id": r.track_id, "track_name": r.track_name, "artist_name": r.artist_name,
                     "release_year": r.release_year, "source": r.source, "level": r.level, "spotify_tempo": r.tempo,
                     **{k: v for k, v in mid.items() if k.startswith("midi_")},
                     **{k: v for k, v in a.items() if k in ("audio_tempo", "octave_k")}})
    out = pd.DataFrame(rows)
    rng = np.random.default_rng(7)
    n = len(keep)
    out["pattern_sim"] = [pattern_sim(a, mid) for a, mid in keep]
    out["chroma_sim"] = [float(a["chroma"] @ mid["chroma"]) for a, mid in keep]
    # baseline: same audio vs other tracks' MIDI
    other = [rng.choice([j for j in range(n) if j != i], n_baseline, replace=False) for i in range(n)]
    out["pattern_sim_random"] = [np.nanmean([pattern_sim(keep[i][0], keep[j][1]) for j in other[i]]) for i in range(n)]
    out["chroma_sim_random"] = [np.mean([keep[i][0]["chroma"] @ keep[j][1]["chroma"] for j in other[i]]) for i in range(n)]
    ratio = out.audio_tempo / out.midi_tempo
    out["tempo_err_pct"] = (ratio - 1).abs() * 100                              # raw
    out["tempo_err_oct_pct"] = (ratio * 2.0 ** out.octave_k - 1).abs() * 100     # octave-corrected
    out["tempo_ok"] = out.tempo_err_pct <= 4
    out["tempo_ok_oct"] = out.tempo_err_oct_pct <= 4
    return out


def summary(d: pd.DataFrame) -> str:
    real = d[d.midi_tempo_changes.gt(1) | d.midi_tempo.ne(120)]  # MIDIs that really carry a tempo
    lines = [f"tracks compared: {len(d)} (MIDI with a real tempo: {len(real)})",
             f"tempo within 4%:            {real.tempo_ok.mean():.1%}",
             f"tempo within 4% (octave ok): {real.tempo_ok_oct.mean():.1%}",
             f"Spotify tempo vs MIDI within 4% (octave ok): "
             f"{((real.spotify_tempo / real.midi_tempo * 2.0 ** np.round(np.log2(real.midi_tempo / real.spotify_tempo)) - 1).abs() <= .04).mean():.1%}"]
    p = d.dropna(subset=["pattern_sim"])
    lines += [f"drum pattern sim: {p.pattern_sim.mean():.3f}  vs random MIDI {p.pattern_sim_random.mean():.3f}  "
              f"(real > random in {(p.pattern_sim > p.pattern_sim_random).mean():.1%}, n={len(p)} with drums)",
              f"pitch-class sim:  {d.chroma_sim.mean():.3f}  vs random MIDI {d.chroma_sim_random.mean():.3f}  "
              f"(real > random in {(d.chroma_sim > d.chroma_sim_random).mean():.1%})"]
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--scope", choices=["all", "title_artist"], default="all")
    ap.add_argument("--exclude", help="parquet of an earlier run: skip the track_ids it already has")
    ap.add_argument("--out", default="data/processed/analysis/audio_vs_midi_{scope}.parquet")
    a = ap.parse_args()
    res = run(a.manifest, a.scope, exclude=a.exclude)
    res.to_parquet(repo_path(a.out.format(scope=a.scope)), index=False)
    print(summary(res))
    for lvl, g in res.groupby("level"):
        print(f"\n[{lvl}]\n" + summary(g))
