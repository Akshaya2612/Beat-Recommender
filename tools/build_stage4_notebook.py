"""Builds notebooks/stage4_search_and_recs.ipynb from notebooks/stage3_train_evaluate.ipynb.

Stage 3 is left untouched. Stage 4 is a copy of it with three changes, plus new sections at the end:
  * reads the MERGED catalog (merged/ prefix: 1980-2025) instead of the container root,
  * writes to curated/ (never models/ or results/) and does not push to Hugging Face by default,
  * sections 16-17: identify a song with AudD, search by metadata.

Run:  python tools/build_stage4_notebook.py
(tests/test_stage4_search.py runs the new sections' code on a tiny fake catalog.)
"""
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "notebooks" / "stage3_train_evaluate.ipynb"
DST = ROOT / "notebooks" / "stage4_search_and_recs.ipynb"

INTRO = """
> **Stage 4** = stage 3 (unchanged training and evaluation) + three differences:
> 1. **Data:** reads `merged/` (Akshaya's 2000-2025 catalog + Santi's 1980-1999 batch, 273,676 songs with MERT).
>    Her degraded copies (`embeddings/augmented`, `embeddings/robust`) are read from the container root.
> 2. **Output:** everything is written under `curated/` (never `models/` or `results/`); the Hugging Face push is off.
> 3. **New sections 16-17:** identify a song with AudD and find it in the catalog, and search by tempo / key / genre /
>    artist / year / lyrics.
"""

DOWNLOAD = '''
cc = None
PREFIX = "merged/"                  # manifest + MERT embeddings of the merged catalog (stage 3 used the container root)
EXTRA = ["embeddings/robust/", "embeddings/augmented/mert/",     # Akshaya's degraded copies; songs outside merged are ignored
         "bpm/all.parquet"]                                       # librosa BPM (--bpm job), for the tempo tie-break
ACCOUNT_URL = "https://fundamentalsofml510.blob.core.windows.net"
if TEST_DATA:
    DATA = Path(TEST_DATA)
else:
    from azure.storage.blob import ContainerClient
    try:                            # a connection string / SAS secret, if you have one ...
        cc = ContainerClient.from_connection_string(get_secret_quiet("AZURE_CONN"), CONTAINER)
    except KeyError:
        if ENV in ("colab", "kaggle"):
            # no `az login` in Colab/Kaggle: the secret is missing or this notebook has no access to it.
            # Colab: key icon -> AZURE_CONN -> turn on "Notebook access" FOR THIS NOTEBOOK (each notebook asks
            # separately). Or paste the connection string at the prompt below.
            print("AZURE_CONN secret not available to this notebook")
            cc = ContainerClient.from_connection_string(get_secret("AZURE_CONN"), CONTAINER)
        else:                       # on your own machine: your Azure login (`az login` once; data role on the container)
            from azure.identity import DefaultAzureCredential
            cc = ContainerClient(ACCOUNT_URL, CONTAINER, credential=DefaultAzureCredential())

    def download(prefix, strip=""):
        n = 0
        for b in cc.list_blobs(name_starts_with=prefix):
            if not b.name.endswith(".parquet"):
                continue
            dest = DATA / b.name[len(strip):]
            if not dest.exists() or dest.stat().st_size != b.size:
                dest.parent.mkdir(parents=True, exist_ok=True)
                with open(dest, "wb") as f:
                    cc.download_blob(b.name, max_concurrency=4).readinto(f)
            n += 1
            print(f"  {n:3d}  {b.name}  ({b.size / 1e6:.1f} MB)", flush=True)
        return n

    for p in ["manifest.parquet", "embeddings/mert/"]:
        print(f"{PREFIX}{p}: {download(PREFIX + p, strip=PREFIX)} files")
    for p in EXTRA:
        print(f"{p}: {download(p)} files")
'''

# ---- new sections ---------------------------------------------------------------------------------------------

S16_MD = """
## 16. Identify a song (AudD) and find it in the catalog

AudD is a song recognizer (like Shazam): send a few seconds of audio, get back title and artist (and Spotify / Deezer ids).
**It is used only to identify the song, not to recommend.** The id or the title + artist is then looked up in OUR catalog:

1. Spotify id (our `track_id`) or Deezer id: exact match.
2. Normalized title + artist (lower case, no accents, no "(feat. ...)" or "- Remastered"); a similar artist spelling is accepted.
3. Not found: the song is not in the catalog. Then the clip itself must be embedded (what the demo app does).

Set the secret `AUDD_API_TOKEN` to call the API. **The clip leaves your machine**: use only audio you may share.
"""

S16_CODE = r'''
import unicodedata, difflib

def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)                 # (feat. X), [Remastered 2011]
    s = re.sub(r"\s-\s.*$", " ", s)                         # "Song - 2011 Remaster"
    s = re.sub(r"\b(feat|ft|featuring)\b.*$", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def lead_artist(s):
    return norm(re.split(r",|&|;|\bfeat\b|\bft\b|\band\b", str(s or ""), maxsplit=1, flags=re.I)[0])

_title = [norm(t) for t in cat["track_name"].to_list()]
_artist = [lead_artist(a) for a in cat["artist"].to_list()]
_artist_arr = np.array(_artist)
BY_TITLE = {}
for _i, _t in enumerate(_title):
    BY_TITLE.setdefault(_t, []).append(_i)
BY_SPOTIFY = {t: i for i, t in enumerate(cat["track_id"].to_list())}
BY_DEEZER = ({str(int(v)): i for i, v in enumerate(cat["deezer_id"].to_list()) if v is not None and v == v}
             if "deezer_id" in cat.columns else {})

def find_in_catalog(title=None, artist=None, spotify_id=None, deezer_id=None):
    """-> (catalog row or None, how it matched). Exact ids first, then title + artist."""
    if spotify_id and spotify_id in BY_SPOTIFY:
        return BY_SPOTIFY[spotify_id], "spotify id"
    if deezer_id and str(deezer_id) in BY_DEEZER:
        return BY_DEEZER[str(deezer_id)], "deezer id"
    a = lead_artist(artist)
    score = lambda i: difflib.SequenceMatcher(None, a, _artist[i]).ratio()
    best = max(BY_TITLE.get(norm(title), []), key=score, default=None)
    # ponytail: exact title only; typos in the title are not matched (difflib over 270k titles is slow)
    if best is not None and score(best) >= 0.8:
        return best, "title + artist" if score(best) == 1 else f"title + similar artist ({score(best):.2f})"
    return None, "not in the catalog"

def audd_identify(audio_path, token=None, timeout=60):
    """Send a short clip to AudD. Returns its `result` dict (title, artist, spotify, deezer...) or None if it knows no song."""
    import requests
    token = token or get_secret_quiet("AUDD_API_TOKEN")
    with open(audio_path, "rb") as f:
        r = requests.post("https://api.audd.io/", data={"api_token": token, "return": "spotify,deezer"},
                          files={"file": f}, timeout=timeout)
    r.raise_for_status()
    j = r.json()
    if j.get("status") != "success":
        raise RuntimeError(j.get("error") or j)
    return j.get("result")

def identify(audio_path=None, result=None):
    """Clip (or an AudD result you already have) -> {"index": catalog row or None, "how": ..., "audd": result}."""
    result = result or (audd_identify(audio_path) if audio_path else None)
    if not result:
        return {"index": None, "how": "AudD did not recognise the clip", "audd": None}
    i, how = find_in_catalog(result.get("title"), result.get("artist"),
                             (result.get("spotify") or {}).get("id"), (result.get("deezer") or {}).get("id"))
    return {"index": i, "how": how, "audd": result}

KEY_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
def col(name, default, dtype=float):               # a manifest column, or a default if this catalog lacks it
    return cat[name].to_numpy().astype(dtype) if name in cat.columns else np.full(N, default, dtype=dtype)

KEY_ARR, MODE_ARR = col("key", -1, int), col("mode", -1, int)
CARD = cat.select([c for c in ["track_name", "artist", "genre", "release_year", "tempo", "popularity"] if c in cat.columns]).to_pandas()
CARD["key"] = [f"{KEY_NAMES[k]} {'major' if m == 1 else 'minor'}" if 0 <= k < 12 else "?" for k, m in zip(KEY_ARR, MODE_ARR)]

def show(idx):
    return CARD.iloc[list(idx)].reset_index().rename(columns={"index": "row"})

def recommend(q, k=10, mask=None, w=None, same_artist=True, cands=None):
    """Songs closest to catalog song q (style + groove blend), tempo as a tie-break like the demo.
    mask: bool array of allowed songs. The tie-break only reorders the `cands` closest ones."""
    w = TEMPO_WEIGHT if w is None else w
    cands = max(cands or TIE_CANDIDATES, k)
    s = Z_final @ Z_final[q]
    s[q] = -np.inf
    if mask is not None:
        s[~mask] = -np.inf
    if not same_artist:
        s[artist_id == artist_id[q]] = -np.inf
    top = np.argpartition(-s, min(cands, len(s) - 1))[:cands]
    top = top[np.isfinite(s[top])]
    score = s[top] + w * closeness(BPM_L[[q]], BPM_L[top])[0]
    return top[np.argsort(-score)][:k]
'''

S16_DEMO = r'''
# Offline demo: pretend AudD recognised a song that IS in the catalog (messy title and artist on purpose).
# With a real clip:  hit = identify(audio_path="clip.mp3")      (needs the AUDD_API_TOKEN secret)
q0 = int(np.random.default_rng(SEED).integers(N))
fake_audd = {"title": cat["track_name"][q0].upper() + " - Remastered 2011", "artist": cat["artist"][q0] + " feat. Someone"}
hit = identify(result=fake_audd)
print("AudD says:", fake_audd, "\n->", hit["how"], "| row", hit["index"], "| expected", q0)
if hit["index"] is not None:
    print("\nSounds like", CARD.iloc[hit["index"]]["track_name"], "-", CARD.iloc[hit["index"]]["artist"])
    display(show(recommend(hit["index"], k=10)))
'''

S17_MD = """
## 17. Search the catalog by tempo, key, genre, artist, year or lyrics

Plain filters over the manifest (no model). They can be combined, and with `near=<row>` the matches are ordered by how much
they sound like that song (section 16), otherwise by popularity.

- **tempo** accepts the same BPM, half time and double time (85 and 170 feel alike), within `bpm_tol` (default 4%).
- **key** is `"A minor"`, `"F#"`, `"Bb major"`... (Spotify key and mode; both columns are complete).
- **genre** is one of the broad genres of section 2. **lyrics** needs `lyrics.parquet` (Genius, 21% of the catalog, mostly 1980-2019);
  it is course-only data: it stays local, never in git.
"""

S17_CODE = r'''
YEAR_ARR, POP_ARR, ENERGY_ARR = col("release_year", 0, int), col("popularity", 0), col("energy", np.nan)
EXPLICIT_ARR = col("explicit", 0, int)
GENRE_NAMES = [name for name, _ in BUCKETS] + ["other"]
FLATS = {"DB": "C#", "EB": "D#", "GB": "F#", "AB": "G#", "BB": "A#"}

def parse_key(text):
    """'A minor' -> (9, 0); 'F#' -> (6, None); 'Bb major' -> (10, 1)."""
    m = re.match(r"\s*([A-Ga-g])\s*([#b♯♭]?)\s*(major|maj|minor|min|m)?\s*$", str(text))
    if not m:
        raise ValueError(f"cannot read the key {text!r}")
    note = (m.group(1) + m.group(2).replace("♯", "#").replace("♭", "b")).upper()
    note = FLATS.get(note, note)
    mode = m.group(3) and (1 if m.group(3).lower().startswith("maj") else 0)
    return KEY_NAMES.index(note), mode

LYR = None
def load_lyrics(path=None):
    """Lyrics of the catalog songs only (about 58k rows). Local file first (LYRICS_PARQUET or data/lyrics.parquet), else Azure."""
    global LYR
    p = Path(path or os.environ.get("LYRICS_PARQUET") or DATA / "lyrics.parquet")
    if not p.exists() and cc is not None:
        name = "santiago-copy/hitradar/processed/lyrics.parquet"           # 1.7 GB, same file as hit-radar's lyrics.parquet
        print("downloading", name)
        with open(p, "wb") as f:
            cc.download_blob(name, max_concurrency=4).readinto(f)
    LYR = (pl.scan_parquet(p).filter(pl.col("track_id").is_in(cat["track_id"].to_list()))
             .select("track_id", pl.col("lyrics").str.to_lowercase()).collect())
    print(f"lyrics for {LYR.height:,} of {N:,} catalog songs ({LYR.height / N:.0%})")

def filter_mask(bpm=None, bpm_tol=0.04, key=None, genres=None, artist=None, years=None, lyric=None,
                clean=False, min_energy=None, min_popularity=None):
    m = np.ones(N, dtype=bool)
    if bpm:
        m &= tempo_match(float(bpm), tempo, tol=bpm_tol)
    if key:
        pitch, mode = parse_key(key)
        m &= KEY_ARR == pitch
        if mode is not None:
            m &= MODE_ARR == mode
    if genres:
        m &= np.isin(genre_arr, [genres] if isinstance(genres, str) else list(genres))
    if artist:
        m &= np.char.find(_artist_arr, norm(artist)) >= 0
    if years:
        m &= (YEAR_ARR >= years[0]) & (YEAR_ARR <= years[1])
    if lyric:
        if LYR is None:
            raise RuntimeError("run load_lyrics() first (lyrics are optional and large)")
        hits = LYR.filter(pl.col("lyrics").str.contains(lyric.lower(), literal=True))["track_id"].to_numpy()
        m &= np.isin(cat["track_id"].to_numpy(), hits)
    if clean:
        m &= EXPLICIT_ARR == 0
    if min_energy is not None:
        m &= ENERGY_ARR >= min_energy
    if min_popularity is not None:
        m &= POP_ARR >= min_popularity
    return m

def search_catalog(near=None, k=10, **filters):
    """filters: see filter_mask. near: catalog row to order the matches by similarity (else by popularity)."""
    m = filter_mask(**filters)
    print(f"{int(m.sum()):,} songs match")
    if not m.any():
        return CARD.iloc[:0]
    if near is not None:
        return show(recommend(near, k=k, mask=m, cands=max(TIE_CANDIDATES, 5 * k)))
    idx = np.where(m)[0]
    return show(idx[np.argsort(-POP_ARR[idx])][:k])
'''

S17_DEMO = r'''
display(search_catalog(bpm=170, genres="rock", years=(1980, 1999)))
display(search_catalog(key="A minor", genres="metal", k=5))
display(search_catalog(artist="queen", k=5))
# lyrics are optional: load_lyrics(); search_catalog(lyric="dancing in the dark")
'''

SECTIONS = [("md", S16_MD), ("code", S16_CODE), ("code", S16_DEMO), ("md", S17_MD), ("code", S17_CODE),
            ("code", S17_DEMO)]


def build():
    nb = nbf.read(SRC, as_version=4)
    cells = nb.cells

    def patch(i, old, new):
        assert old in cells[i].source, f"cell {i} has no {old!r}: did stage 3 change?"
        cells[i].source = cells[i].source.replace(old, new)

    patch(0, "stage3_train_evaluate", "stage4_search_and_recs")
    patch(2, "huggingface_hub", "huggingface_hub azure-identity requests")
    assert cells[5].source.startswith("cc = None"), "cell 5 is no longer the download cell"
    cells[5].source = DOWNLOAD.strip()
    patch(41, 'dest = ("models/" if p.name in MODEL_FILES else "results/") + p.name',
          'dest = "curated/" + ("models/" if p.name in MODEL_FILES else "results/") + p.name     # never the root models/ or results/')
    patch(42, 'HF_REPO = "akshayaGPT/beat-recommender"', 'HF_REPO = "akshayaGPT/beat-recommender-stage4"      # its own repo: never the live demo model')
    patch(37, '["release_year", "popularity", "pop_pct_year", "batch", "tempo"]',
          '["release_year", "popularity", "pop_pct_year", "batch", "tempo", "key", "mode", "explicit", "energy", "valence", "danceability", "acousticness", "instrumentalness", "speechiness", "isrc", "deezer_id"]')   # the stage-4 demo filters on these
    cells[40].source += "\n\nStage 4 writes under `curated/` and pushes to its own Hugging Face repo (`beat-recommender-stage4`), so the live demo model is untouched."
    cells.insert(2, nbf.v4.new_markdown_cell(INTRO.strip()))
    for kind, src in SECTIONS:
        cells.append((nbf.v4.new_markdown_cell if kind == "md" else nbf.v4.new_code_cell)(src.strip()))
    for c in cells:
        if c.cell_type == "code":
            c.outputs, c.execution_count = [], None
    nbf.write(nb, DST)
    print("wrote", DST, f"({len(cells)} cells)")


if __name__ == "__main__":
    build()
