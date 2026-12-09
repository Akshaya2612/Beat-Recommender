"""A tiny blind listening test for the presentation: a few songs you pick, two matches each.

    python tools/live_listening.py MODEL_DIR "Blank Space|Taylor Swift" "Blinding Lights|The Weeknd" ...

For each song (title, then | and the artist; both matched loosely), it finds the song in the catalog
and its closest-sounding song from two systems:
  * raw MERT: the pretrained model's vectors as they are (style.npy)
  * our model: the same ranking as the demo (style/groove blend from blend.json, then the tempo
    re-rank among the 50 closest)
Left out: the same artist (also "feat." credits), any title containing the song's title, and covers,
karaoke, tributes, remixes and similar remakes, so neither match is just the same song again.

It writes, next to MODEL_DIR:
  live_listening.html      one page, Spotify players, the two matches as "A" and "B" in a random order
  listening.json           the same questions for the website's /listening page (no answers in it)
  live_listening_key.txt   which letter is which (keep it for the reveal), and the same as .json

Score the website's answers (stored by the Space in a private dataset):
    python tools/live_listening.py score live_listening_key.json --repo akshayaGPT/beat-listening
MODEL_DIR holds catalog.parquet, index.faiss, style.npy, blend.json and optionally bpm.parquet.
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from listening_kit import PAGE  # noqa: E402

CANDIDATES, TOL = 50, 0.08
# covers, karaoke and other remakes of the query would be a giveaway ("it's the same song!")
REMAKE = re.compile(r"karaoke|cover|tribute|instrumental|made famous|in the style of|originally performed|"
                    r"backing track|lullaby|8 ?bit|piano version|music box|sped up|slowed|nightcore|"
                    r"reverb|acapella|a cappella|remix|rendition|workout|vs\.?", re.I)


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\s*[\(\[].*?[\)\]]", "", s)            # drop "(feat. ...)", "[Remastered]"
    s = re.sub(r"\s+-\s+.*$", "", s)                     # drop " - Radio Edit"
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def load(model_dir):
    d = Path(model_dir)
    cat = pl.read_parquet(d / "catalog.parquet")
    style = np.load(d / "style.npy", mmap_mode="r")
    import faiss
    index = faiss.read_index(str(d / "index.faiss"))
    groove = index.reconstruct_n(0, index.ntotal).astype(np.float32)
    blend = json.loads((d / "blend.json").read_text()) if (d / "blend.json").exists() else {}
    if (d / "bpm.parquet").exists():
        bpm = dict(pl.read_parquet(d / "bpm.parquet").select("track_id", "bpm").iter_rows())
        tempo = np.array([bpm.get(t) or np.nan for t in cat["track_id"]], dtype=float)
    else:
        tempo = cat["tempo"].cast(pl.Float64).fill_null(float("nan")).to_numpy() if "tempo" in cat.columns \
            else np.full(cat.height, np.nan)
    return cat, style, groove, blend, tempo


def sims(mat, q, chunk=50_000):
    out = np.empty(len(mat), dtype=np.float32)
    for s in range(0, len(mat), chunk):
        out[s:s + chunk] = np.asarray(mat[s:s + chunk], dtype=np.float32) @ q
    return out


def closeness(q, t):
    if not np.isfinite(q) or q <= 0:
        return np.zeros_like(t)
    err = np.min([np.abs(t / (q * m) - 1) for m in (1.0, 0.5, 2.0)], axis=0)
    return np.where(np.isfinite(err), np.clip(1 - err / TOL, 0, 1), 0.0)


def find(cat, query):
    title, _, artist = query.partition("|")
    t, a = norm(title), norm(artist)
    names = [norm(x) for x in cat["name"].to_list()]
    artists = [norm(x) for x in cat["artist"].to_list()]
    hits = [i for i, (n, ar) in enumerate(zip(names, artists)) if n == t and (not a or a in ar)]
    if not hits:
        hits = [i for i, (n, ar) in enumerate(zip(names, artists)) if t in n and (not a or a in ar)]
    if not hits:
        near = [f"{cat['name'][i]} | {cat['artist'][i]}" for i, ar in enumerate(artists) if a and a in ar][:15]
        return None, near
    pop = cat["popularity"].to_numpy() if "popularity" in cat.columns else np.zeros(cat.height)
    raw_names = cat["name"].to_list()
    exact = [i for i in hits if str(raw_names[i]).strip().lower() == title.strip().lower()]
    return max(exact or hits, key=lambda i: pop[i]), []     # the original title before "(Remix)" etc.


def best_match(scores, q_idx, cat, banned_artist, banned_title, tempo=None, tempo_weight=0.0):
    order = np.argsort(-scores)[: CANDIDATES * 20]
    names = cat["name"].to_list()
    artists = cat["artist"].to_list()
    def ok(i):
        n, a, raw = norm(names[i]), norm(artists[i]), f"{names[i]} {artists[i]}"
        return (i != q_idx and a != banned_artist and banned_artist not in a
                and banned_title not in n and n not in banned_title and not REMAKE.search(raw))
    cand = [i for i in order if ok(i)][:CANDIDATES]
    cand = np.array(cand)
    total = scores[cand] + (tempo_weight * closeness(tempo[q_idx], tempo[cand]) if tempo is not None else 0)
    return int(cand[np.argmax(total)])


def main(model_dir, queries, seed=5):
    cat, style, groove, blend, tempo = load(model_dir)
    alpha = float(blend.get("alpha_style", 0.0))
    tw = float(blend.get("tempo_weight", 0.05))
    ids, names, artists = cat["track_id"].to_list(), cat["name"].to_list(), cat["artist"].to_list()
    rng = np.random.default_rng(seed)
    questions, key, key_rows = [], [], []
    for query in queries:
        qi, near = find(cat, query)
        if qi is None:
            print(f"\nnot in the catalog: {query}")
            if near:
                print("  songs by that artist that are:\n   " + "\n   ".join(near))
            continue
        qs = np.asarray(style[qi], dtype=np.float32)
        raw = sims(style, qs)
        ours = alpha * raw + (1 - alpha) * (groove @ groove[qi])
        ban_a, ban_t = norm(artists[qi]), norm(names[qi])
        picks = {"raw MERT": best_match(raw, qi, cat, ban_a, ban_t),
                 "our model": best_match(ours, qi, cat, ban_a, ban_t, tempo, tw)}
        letters = list(rng.permutation(["A", "B"]))
        matches = []
        for letter, (system, m) in sorted(zip(letters, picks.items())):
            matches.append({"letter": letter, "song": names[m], "artist": artists[m], "id": ids[m]})
            key.append(f"{names[qi]} ({artists[qi]}): {letter} = {system}  ->  {names[m]} by {artists[m]}")
            key_rows.append({"song": names[qi], "artist": artists[qi], "letter": letter, "system": system})
        questions.append({"song": names[qi], "artist": artists[qi], "id": ids[qi], "matches": matches})
        print(f"\n{names[qi]} · {artists[qi]}")
        for m in matches:
            print(f"  {m['letter']}: {m['song']} · {m['artist']}   https://open.spotify.com/track/{m['id']}")
    if not questions:
        sys.exit("none of the songs were found")
    out = Path(model_dir).parent
    page = (PAGE.replace("__QUESTIONS__", json.dumps(questions, ensure_ascii=False).replace("</", "<\\/"))
                .replace("then play the three matches", "then play the two matches")
                .replace("About 15 minutes; your progress is saved in this browser.", "About 5 minutes.")
                .replace('const total = QUESTIONS.length * 3;', 'const total = QUESTIONS.length * 2;'))
    (out / "live_listening.html").write_text(page, encoding="utf-8")
    (out / "live_listening_key.txt").write_text("\n".join(key) + "\n", encoding="utf-8")
    (out / "live_listening_key.json").write_text(json.dumps(key_rows, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "listening.json").write_text(json.dumps({"test": "live", "questions": questions},
                                                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nwrote {out / 'live_listening.html'}, {out / 'listening.json'} (for the website) "
          f"and {out / 'live_listening_key.txt'} (the reveal)")
    return questions, key


def score(key_json, repo=None, folder=None):
    """Un-blind the website's answers: average rating per system and per song, and votes per song."""
    key = {(k["song"], k["letter"]): k["system"] for k in json.loads(Path(key_json).read_text())}
    if repo:
        from huggingface_hub import snapshot_download
        folder = snapshot_download(repo, repo_type="dataset", allow_patterns=["answers/*.json"])
    files = sorted(Path(folder).rglob("*.json"))
    rows = []
    for f in files:
        sub = json.loads(f.read_text())
        for r in sub.get("ratings", []):
            system = key.get((r["song"], r["letter"]))
            if system:
                rows.append({"rater": sub.get("rater", f.stem), "song": r["song"], "system": system,
                             "rating": int(r["rating"])})
    if not rows:
        sys.exit("no answers matched the key: check that the key and the website's listening.json are from the same run")
    df = pl.DataFrame(rows)
    print(f"{df['rater'].n_unique()} people, {df['song'].n_unique()} songs, {df.height} ratings\n")
    print(df.group_by("system").agg(pl.col("rating").mean().round(2).alias("mean rating (1-5)"),
                                    pl.len().alias("ratings")).sort("system"))
    wide = (df.group_by("rater", "song", "system").agg(pl.col("rating").mean())
              .pivot(on="system", index=["rater", "song"], values="rating"))
    if {"our model", "raw MERT"} <= set(wide.columns):
        d = (wide["our model"] - wide["raw MERT"]).drop_nulls()
        print(f"\nour model rated higher than raw MERT in {(d > 0).mean():.0%} of answers "
              f"(lower {(d < 0).mean():.0%}, tied {(d == 0).mean():.0%})")
        per_song = (wide.with_columns((pl.col("our model") > pl.col("raw MERT")).alias("ours"),
                                      (pl.col("our model") < pl.col("raw MERT")).alias("mert"))
                        .group_by("song").agg(pl.col("ours").sum().alias("preferred ours"),
                                              pl.col("mert").sum().alias("preferred raw MERT")).sort("song"))
        print("\nper song (number of people):")
        print(per_song)
    return df


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "score":
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd"); ap.add_argument("key")
        ap.add_argument("--repo"); ap.add_argument("--dir")
        a = ap.parse_args()
        score(a.key, a.repo, a.dir)
    elif len(sys.argv) < 3:
        sys.exit(__doc__)
    else:
        main(sys.argv[1], sys.argv[2:])
