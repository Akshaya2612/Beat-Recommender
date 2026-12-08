"""Beat Recommender, stage 4 demo (Santi): demo/app.py plus AudD song identification in the backend.

New vs demo/app.py: if the AUDD_API_TOKEN secret is set, every clip is first sent to AudD; when the song it names is in the catalog,
that song's own vectors are used as the query (otherwise the clip is embedded as before). Everything else is unchanged.
LOCAL_ASSETS=<folder> reads the model files locally instead of from the Hub.

Original docstring:

Beat Recommender demo: record or upload audio, get songs that sound alike.

Runs as a Hugging Face Space (Gradio, ZeroGPU). Expects in the Space:
  app.py, encoder.py (copied from embed/), requirements.txt, packages.txt
and two Space settings:
  MODEL_REPO  variable, e.g. "your-username/beat-recommender"
  HF_TOKEN    secret, a read token that can see that (private) repo

Model repo files (written by the notebook): head.pt, index.faiss, catalog.parquet,
and for the style/groove blend: style.npy, style_center.npy, blend.json.
Optional bpm.parquet (track_id, bpm) from the Modal BPM job: catalog BPM measured with the same
librosa function as your clip. With it, tempo breaks ties among the songs that sound closest.
"""
import html
import json
import os
import sys
from pathlib import Path

import faiss
import gradio as gr
import numpy as np
import polars as pl
import torch
import torch.nn as nn
import torch.nn.functional as F

import shutil
import tempfile
if shutil.which("ffmpeg") is None:        # local Windows run: borrow the binary bundled with `pip install imageio-ffmpeg`
    try:                                  # (a Space gets ffmpeg from packages.txt, so this is skipped there)
        import imageio_ffmpeg
        _bin = Path(tempfile.mkdtemp()); shutil.copy(imageio_ffmpeg.get_ffmpeg_exe(), _bin / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg"))
        os.environ["PATH"] = str(_bin) + os.pathsep + os.environ["PATH"]
    except ImportError:
        print("ffmpeg not found: install it (winget install Gyan.FFmpeg) or `pip install imageio-ffmpeg`")

try:
    import encoder
except ImportError:                                   # running from the repo: demo/ next to embed/
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "embed"))
    import encoder

try:
    import spaces                                     # ZeroGPU: borrow a GPU only while encoding
    gpu = spaces.GPU(duration=30)
except ImportError:
    def gpu(f):
        return f

MIN_SECONDS = 4
TOP_K = 10
CANDIDATES = 50          # tempo only re-orders the 50 songs that sound closest
TEMPO_TOL = 0.08         # within 8% (also at half or double time) counts as the same tempo
TEMPO_WEIGHT = None      # size of the tie-break bonus: Space variable, else blend.json, else 0.05


class Head(nn.Module):                                # must match the notebook's Head
    def __init__(self, d_in=768, d_hidden=512, d_out=128):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_in, d_hidden), nn.GELU(), nn.Dropout(0.1),
                                 nn.Linear(d_hidden, d_out))

    def forward(self, x):
        return F.normalize(self.net(x), dim=-1)


# ------------------------------------------------------------------ assets
REQUIRED = ["head.pt", "index.faiss", "catalog.parquet"]
OPTIONAL = ["style.npy", "style_center.npy", "blend.json", "bpm.parquet"]


def model_files():
    local = os.environ.get("LOCAL_ASSETS")            # for testing without the Hub
    out = {}
    for n in REQUIRED + OPTIONAL:
        if local:
            p = Path(local) / n
            if p.exists():
                out[n] = str(p)
            continue
        from huggingface_hub import hf_hub_download
        try:
            out[n] = hf_hub_download(os.environ["MODEL_REPO"], n, token=os.environ.get("HF_TOKEN"),
                                     revision=os.environ.get("MODEL_REVISION") or None)
        except Exception:
            if n in REQUIRED:
                raise
    missing = [n for n in REQUIRED if n not in out]
    if missing:
        raise FileNotFoundError(f"model repo is missing {missing}")
    return out


files = model_files()
ck = torch.load(files["head.pt"], map_location="cpu", weights_only=False)
head = Head(d_in=ck["d_in"], d_out=ck["d_out"])
head.load_state_dict(ck["state_dict"])
head.eval()
MU, SIGMA = ck["mu"].astype(np.float32), ck["sigma"].astype(np.float32)

index = faiss.read_index(files["index.faiss"])
GROOVE = index.reconstruct_n(0, index.ntotal).astype(np.float32)      # [N, 128] unit vectors
catalog = pl.read_parquet(files["catalog.parquet"])
ROWS = catalog.to_dicts()
# Spotify popularity (0-1, at crawl time) and the hit flag of the hit analysis: top 10% of popularity in its decade.
POP = np.array([r["popularity"] if r.get("popularity") is not None else np.nan for r in ROWS], dtype=float)
_DECADE = np.array([int(r["release_year"]) // 10 * 10 if r.get("release_year") else -1 for r in ROWS])
HIT = np.zeros(len(ROWS), dtype=bool)
for _d in np.unique(_DECADE):
    _m = (_DECADE == _d) & np.isfinite(POP)
    if _d >= 0 and _m.sum() >= 50:
        HIT[_m] = POP[_m] >= np.quantile(POP[_m], 0.9)
if "bpm.parquet" in files:                                            # same tool as the clip
    _bpm = dict(pl.read_parquet(files["bpm.parquet"]).select("track_id", "bpm").iter_rows())
    TEMPO = np.array([_bpm.get(r["track_id"]) or np.nan for r in ROWS], dtype=float)
    BPM_SOURCE = "librosa"
else:                                                                  # older model repos
    TEMPO = np.array([r.get("tempo") or np.nan for r in ROWS], dtype=float)
    BPM_SOURCE = "spotify"

BLEND = json.load(open(files["blend.json"])) if "blend.json" in files else None
STYLE = np.load(files["style.npy"]).astype(np.float32) if BLEND and "style.npy" in files else None
STYLE_CENTER = np.load(files["style_center.npy"]).astype(np.float32) if STYLE is not None else None
STYLE_MODEL = BLEND["style_model"] if STYLE is not None else None
ALPHA = float(BLEND["alpha_style"]) if STYLE is not None else 0.0
if os.environ.get("TEMPO_WEIGHT"):                                      # manual override
    TEMPO_WEIGHT = float(os.environ["TEMPO_WEIGHT"])
elif BLEND and "tempo_weight" in BLEND:                                  # chosen on validation
    TEMPO_WEIGHT = float(BLEND["tempo_weight"])
    CANDIDATES = int(BLEND.get("tempo_candidates", CANDIDATES))
else:
    TEMPO_WEIGHT = 0.05
TEMPO_MAX = 0.4          # right end of the slider: tempo decides the order among the closest-sounding songs

DEVICE = "cuda" if (os.environ.get("SPACES_ZERO_GPU") or torch.cuda.is_available()) else "cpu"
MERT = encoder.MertEncoder(device=DEVICE)
CLAP = encoder.ClapEncoder(device=DEVICE) if STYLE_MODEL == "clap" else None
print(f"ready: {index.ntotal:,} songs, encoder on {DEVICE}, "
      f"style={STYLE_MODEL or 'none'}, default style weight={ALPHA}, "
      f"bpm={BPM_SOURCE} ({np.isfinite(TEMPO).mean():.0%} of songs), tempo tie-break={TEMPO_WEIGHT}")


# ------------------------------------------------------------------ stage 4: identify the song with AudD
import difflib
import hashlib
import re
import unicodedata

AUDD_TOKEN = os.environ.get("AUDD_API_TOKEN")
N = len(ROWS)


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)                 # (feat. X), [Remastered 2011]
    s = re.sub(r"\s-\s.*$", " ", s)                         # "Song - 2011 Remaster"
    s = re.sub(r"\b(feat|ft|featuring)\b.*$", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def lead_artist(s):
    return norm(re.split(r",|&|;|\bfeat\b|\bft\b|\band\b", str(s or ""), maxsplit=1, flags=re.I)[0])


_artist = [lead_artist(r.get("artist")) for r in ROWS]
# For filtering results: the same song under another release (single vs album, remaster, clean/explicit) shares its
# normalized title + lead artist. When AudD names the song, its artist's other songs are left out too (set the Space
# variable EXCLUDE_SAME_ARTIST=0 to keep them), so the list is "other artists that sound like it", as in the evaluation.
ARTIST_KEY = np.array(_artist, dtype=object)
TITLE_KEY = np.array([norm(r.get("name")) for r in ROWS], dtype=object)
EXCLUDE_SAME_ARTIST = os.environ.get("EXCLUDE_SAME_ARTIST", "1") != "0"
BY_TITLE = {}
for _i, _r in enumerate(ROWS):
    BY_TITLE.setdefault(norm(_r.get("name")), []).append(_i)
BY_SPOTIFY = {r["track_id"]: i for i, r in enumerate(ROWS)}
BY_DEEZER = {str(int(r["deezer_id"])): i for i, r in enumerate(ROWS) if r.get("deezer_id") is not None}


def find_in_catalog(title=None, artist=None, spotify_id=None, deezer_id=None):
    """-> (catalog row or None, how it matched). Exact ids first, then normalized title + artist."""
    if spotify_id and spotify_id in BY_SPOTIFY:
        return BY_SPOTIFY[spotify_id], "spotify id"
    if deezer_id and str(deezer_id) in BY_DEEZER:
        return BY_DEEZER[str(deezer_id)], "deezer id"
    a = lead_artist(artist)
    score = lambda i: difflib.SequenceMatcher(None, a, _artist[i]).ratio()
    best = max(BY_TITLE.get(norm(title), []), key=score, default=None)
    if best is not None and score(best) >= 0.8:
        return best, "title + artist" if score(best) == 1 else f"title + similar artist ({score(best):.2f})"
    return None, "not in the catalog"


def audd_identify(audio_path, timeout=60):
    """Send the clip to AudD (it leaves this Space). Returns its result dict, or None if it knows no song."""
    import requests
    with open(audio_path, "rb") as f:
        r = requests.post("https://api.audd.io/", data={"api_token": AUDD_TOKEN, "return": "spotify,deezer"},
                          files={"file": f}, timeout=timeout)
    r.raise_for_status()
    j = r.json()
    if j.get("status") != "success":
        raise RuntimeError(j.get("error") or j)
    return j.get("result")


def catalog_query(i):
    """A query built from a catalog song's own vectors (no audio needed)."""
    bpm = TEMPO[i]
    return {"groove": GROOVE[i], "style": STYLE[i] if STYLE is not None else None,
            "bpm": float(bpm) if np.isfinite(bpm) else None, "n_slices": 0, "self": i}



# ------------------------------------------------------------------ encode
@gpu
def encode_all(mert_slices, clap_slices):
    m = MERT.encode(mert_slices)
    c = CLAP.encode(clap_slices) if clap_slices else None
    return m, c


def query_vectors(data: bytes):
    wav = encoder.decode(data, MERT.sr)
    if len(wav) < MIN_SECONDS * MERT.sr:
        return None, len(wav) / MERT.sr
    mert_sl = encoder.slices(encoder.window(wav, MERT.sr), MERT.sr)
    clap_sl = None
    if CLAP is not None:
        cw = encoder.decode(data, CLAP.sr)
        clap_sl = encoder.slices(encoder.window(cw, CLAP.sr), CLAP.sr)
    raw_m, raw_c = encode_all(mert_sl, clap_sl)

    with torch.no_grad():
        z = head(torch.from_numpy((raw_m - MU) / SIGMA))
    q_groove = F.normalize(z.mean(0, keepdim=True), dim=-1).numpy()[0]   # same recipe as catalog songs
    q_style = None
    if STYLE is not None:
        raw = raw_c if STYLE_MODEL == "clap" else raw_m
        v = raw.mean(0) - STYLE_CENTER
        q_style = (v / (np.linalg.norm(v) + 1e-8)).astype(np.float32)
    return {"groove": q_groove, "style": q_style, "bpm": encoder.estimate_bpm(encoder.decode(data, encoder.BPM_SR)),
            "n_slices": len(mert_sl)}, None


# ------------------------------------------------------------------ render
# The HTML below is also read by the web app in hit-radar (web/src/lib/parseResults.ts), so its
# shape is a contract: each card is <div> > <div> > [left <div>, right <div>] + <iframe>; the left
# <div> holds one <b> "N. title" and exactly two <span>s (artist, "genre · year"); the right <div>
# holds "NNN BPM", "✓ same tempo|half-time|double-time" and "similarity 0.83". The summary keeps
# "~NNN BPM" and "n/10 matches share", and the footnote stays a top-level <p>. Restyle with classes.
def tempo_relation(q, t, tol=TEMPO_TOL):
    if not q or not t or np.isnan(t):
        return None
    for mult, label in ((1.0, "same tempo"), (0.5, "half-time"), (2.0, "double-time")):
        if abs(t / (q * mult) - 1) <= tol:
            return label
    return None


def tempo_closeness(q, t):
    """1 = same tempo (or exactly half/double), falling to 0 at 8% off."""
    if not q or not np.isfinite(t):
        return 0.0
    err = min(abs(t / (q * m) - 1) for m in (1.0, 0.5, 2.0))
    return max(0.0, 1.0 - err / TEMPO_TOL)


def card(row, score, rank, q_bpm, bpm, hit=False):
    name, artist = html.escape(str(row["name"])), html.escape(str(row["artist"]))
    meta = [html.escape(str(row.get("genre") or ""))]
    if row.get("release_year"):
        meta.append(str(row["release_year"]))
    side = ""
    if np.isfinite(bpm):
        rel = tempo_relation(q_bpm, bpm)
        side = f"<b class='br-badge br-mono'>{bpm:.0f} BPM</b>"
        if rel:
            side += f" <span class='br-badge br-badge--green'>✓ {rel}</span>"
    pop = row.get("popularity")
    pop_line = ""
    if pop is not None:
        decade = f"{int(row['release_year']) // 10 * 10}s" if row.get("release_year") else ""
        pop_line = (f"<span class='br-card__pop'>popularity {100 * float(pop):.0f}/100"
                    + (f" · <b class='br-hit'>hit of the {decade}</b>" if hit and decade else "") + "</span>")
    fill = max(0.0, min(1.0, float(score))) * 100
    embed = f"https://open.spotify.com/embed/track/{html.escape(str(row['track_id']))}"
    return f"""
    <div class="br-card">
      <div class="br-card__row">
        <div class="br-card__info"><b class="br-card__title"><em class="br-mono br-card__rank">{rank:02d}.</em> {name}</b>
          <span class="br-card__artist">{artist}</span>
          <span class="br-card__meta">{' · '.join(m for m in meta if m)}</span>{pop_line}</div>
        <div class="br-card__side"><div class="br-card__badges">{side}</div>
          <div class="br-card__match"><span class="br-mono br-card__score">similarity {score:.2f}</span>
            <i class="br-bar"><i style="width:{fill:.0f}%"></i></i></div></div>
      </div>
      <iframe src="{embed}" width="100%" height="80" frameborder="0" loading="lazy"
              allow="encrypted-media" class="br-card__player"></iframe>
    </div>"""


def rank(q, tempo_weight):
    """Top songs by sound (style/groove mix fixed at the weight chosen on validation); then tempo
    re-ranks the CANDIDATES closest ones, with a bonus of up to `tempo_weight` (the slider).
    Returns indices and their sound-similarity scores (what the bar shows)."""
    if q["style"] is not None:
        scores = ALPHA * (STYLE @ q["style"]) + (1 - ALPHA) * (GROOVE @ q["groove"])
    else:
        scores = GROOVE @ q["groove"]
    s = q.get("self")
    if s is not None:                                          # the recognised song: never recommend it back
        same = (TITLE_KEY == TITLE_KEY[s]) & (ARTIST_KEY == ARTIST_KEY[s])
        if EXCLUDE_SAME_ARTIST and ARTIST_KEY[s]:
            same |= ARTIST_KEY == ARTIST_KEY[s]
        scores = np.where(same, -np.inf, scores)
        scores[s] = -np.inf
    w = min(max(float(tempo_weight), 0.0), TEMPO_MAX)          # API callers can't push tempo past the slider's end
    k = min(CANDIDATES, len(scores))
    cand = np.argpartition(-scores, k - 1)[:k]
    cand = cand[np.isfinite(scores[cand])]
    bonus = np.array([w * tempo_closeness(q["bpm"], TEMPO[i]) for i in cand])
    order, seen = [], set()
    for i in cand[np.argsort(-(scores[cand] + bonus))]:        # one entry per song: skip other releases of it
        key = (TITLE_KEY[i], ARTIST_KEY[i])
        if key not in seen:
            seen.add(key); order.append(i)
            if len(order) == TOP_K:
                break
    order = np.array(order, dtype=int)
    return order, scores[order]


def render(q, tempo_weight):
    ids, scores = rank(q, tempo_weight)
    if not len(ids):
        return message("No songs match those filters. Loosen one of them.")
    bpm = q["bpm"]
    matched = sum(1 for i in ids if tempo_relation(bpm, TEMPO[i]))
    used = ("the catalog's own vectors" if q["n_slices"] == 0 else
            "1 ten-second slice" if q["n_slices"] == 1 else f"{q['n_slices']} ten-second slices")
    if bpm:
        summary = (f"<div class='br-summary'><div class='br-summary__bpm'>Your clip: <b>~{bpm:.0f} BPM</b></div>"
                   f"<div class='br-summary__sub'>{matched}/{TOP_K} matches share its tempo (or half/double)</div></div>")
    else:
        summary = ("<div class='br-summary'><div class='br-summary__bpm'>Your clip</div>"
                   "<div class='br-summary__sub'>tempo not detected</div></div>")
    mix = ""
    tie = (f" · tempo re-ranks the {CANDIDATES} closest (weight {float(tempo_weight):.2f})"
           if bpm and float(tempo_weight) > 0 else " · sound only, tempo ignored" if bpm else "")
    pops = POP[ids][np.isfinite(POP[ids])]
    pop_note = (f" Popularity of these sound-alikes: {100 * pops.min():.0f} to {100 * pops.max():.0f} out of 100;"
                f" {int(HIT[ids].sum())} of {len(ids)} were hits of their decade." if len(pops) else "")
    note = (f"<p class='br-note'>{q['heard']}</p>" if q.get("heard") else "") + \
        f"<p class='br-note'>Matched {used} against {index.ntotal:,} songs{mix}{tie}.{pop_note}</p>"
    cards = "".join(card(ROWS[i], float(s), r + 1, bpm, TEMPO[i], bool(HIT[i])) for r, (i, s) in enumerate(zip(ids, scores)))
    played = played_card(q["self"], ids) if q.get("self") is not None else ""
    return summary + note + played + cards


def played_card(i, ids):
    """The song AudD recognised, shown above its sound-alikes so their popularity can be compared."""
    row = ROWS[i]
    name, artist = html.escape(str(row["name"])), html.escape(str(row["artist"]))
    meta = " · ".join(m for m in [html.escape(str(row.get("genre") or "")), str(row.get("release_year") or "")] if m)
    pop, others = POP[i], POP[ids][np.isfinite(POP[ids])]
    pop_txt = ""
    if np.isfinite(pop):
        decade = f"{int(row['release_year']) // 10 * 10}s" if row.get("release_year") else ""
        pop_txt = (f"popularity {100 * pop:.0f}/100"
                   + (f" · <b class='br-hit'>hit of the {decade}</b>" if HIT[i] and decade else ""))
    compare = ""
    if np.isfinite(pop) and len(others):
        less = int((others < pop).sum())
        compare = (f"<p class='br-played__compare'>{less} of the {len(others)} songs that sound like it are less popular "
                   f"(their median: {100 * np.median(others):.0f}/100). Popularity measures attention, not quality.</p>")
    embed = f"https://open.spotify.com/embed/track/{html.escape(str(row['track_id']))}"
    return f"""
    <div class="br-played">
      <div class="br-played__label br-mono">You played</div>
      <b class="br-card__title">{name}</b><span class="br-card__artist">{artist}</span>
      <span class="br-card__meta">{meta}</span><span class="br-card__pop">{pop_txt}</span>
      {compare}
      <iframe src="{embed}" width="100%" height="80" frameborder="0" loading="lazy"
              allow="encrypted-media" class="br-card__player"></iframe>
    </div>
    <div class="br-played__label br-mono">Songs that sound like it</div>"""


def message(text):
    return f"<p class='br-message'>{text}</p>"


_AUDD_SEEN = {}


def identify_clip(audio_path):
    """AudD in the background: (catalog row or None, a one-line note). One call per distinct clip: it costs credits."""
    if not AUDD_TOKEN:
        return None, None
    key = hashlib.md5(Path(audio_path).read_bytes()).hexdigest()
    if key not in _AUDD_SEEN:
        try:
            res = audd_identify(audio_path)
        except Exception as e:
            return None, f"AudD failed ({type(e).__name__}); using the clip's sound."
        if not res:
            _AUDD_SEEN[key] = (None, "AudD did not recognise the clip; using its sound.")
        else:
            i, how = find_in_catalog(res.get("title"), res.get("artist"), (res.get("spotify") or {}).get("id"),
                                     (res.get("deezer") or {}).get("id"))
            said = f"AudD heard: {html.escape(str(res.get('title')))} - {html.escape(str(res.get('artist')))}"
            _AUDD_SEEN[key] = (i, f"{said} (found in the catalog by {how}); using that song's vectors." if i is not None
                               else f"{said}. Not in the catalog; using the clip's sound.")
    return _AUDD_SEEN[key]


def search(audio_path, tempo_weight):
    if not audio_path:
        return message("Record or upload a clip first."), None
    i, heard = identify_clip(audio_path)
    q = catalog_query(i) if i is not None else None
    if q is None:
        q, seconds = query_vectors(Path(audio_path).read_bytes())
        if q is None:
            return message(f"That clip is {seconds:.1f} s. Record at least {MIN_SECONDS} seconds "
                           f"(10–15 is best)."), None
    q["heard"] = heard
    return render(q, tempo_weight), q


def rerank(q, tempo_weight):
    if q is None:
        return gr.update()
    return render(q, tempo_weight)


# ---------------------------------------------------------------------- UI
# Dark look shared with the web app in hit-radar: near-black surfaces, hairline borders, Inter, and
# a teal-iris-lavender accent. Light and dark values are the same, so the Space is always dark.
INK, FOG, ASH, GRAPHITE, CARBON, VOID = "#d0d6e0", "#8a8f98", "#62666d", "#23252a", "#0f1011", "#08090a"


def _both(**kw):
    out = {}
    for k, v in kw.items():
        out[k] = v
        out[k + "_dark"] = v
    return out


THEME = gr.themes.Base(
    font=[gr.themes.GoogleFont("Inter"), "ui-sans-serif", "system-ui", "sans-serif"],
    font_mono=["ui-monospace", "JetBrains Mono", "SFMono-Regular", "Menlo", "monospace"],
    radius_size=gr.themes.sizes.radius_md,
).set(**_both(
    body_background_fill=VOID, body_text_color=INK, body_text_color_subdued=FOG,
    background_fill_primary=VOID, background_fill_secondary=CARBON,
    block_background_fill=CARBON, block_border_color=GRAPHITE, block_border_width="1px",
    block_label_background_fill=CARBON, block_label_text_color=FOG, block_title_text_color=INK,
    block_shadow="none", panel_background_fill=VOID,
    border_color_primary=GRAPHITE, input_background_fill=CARBON, input_border_color=GRAPHITE,
    button_primary_background_fill="#4f46e5", button_primary_background_fill_hover="#5b54f0",
    button_primary_text_color="#ffffff", button_primary_border_color="transparent",
    button_secondary_background_fill="transparent", button_secondary_text_color=INK,
    button_secondary_border_color=GRAPHITE,
    slider_color="#ffffff", color_accent_soft="#6366f133", link_text_color=INK,
))

CSS = """
:root { --br-void:#08090a; --br-carbon:#0f1011; --br-obsidian:#161718; --br-graphite:#23252a;
  --br-smoke:#383b3f; --br-ash:#62666d; --br-fog:#8a8f98; --br-mist:#d0d6e0; --br-paper:#fff;
  --br-teal:#02b8cc; --br-iris:#6366f1; --br-lav:#8b5cf6; --br-green:#27a644; }
.gradio-container { max-width: 1200px !important; margin: 0 auto !important; overflow-x: clip; }
footer { display: none !important; }
.br-mono { font-family: ui-monospace, 'JetBrains Mono', SFMono-Regular, Menlo, monospace; letter-spacing: -0.013em; font-style: normal; }

/* header */
.br-top { display:flex; justify-content:space-between; align-items:center; padding: 8px 0 24px; }
.br-brand { display:flex; gap:10px; align-items:center; color: var(--br-paper); font-weight: 510; font-size: 15px; }
.br-brand svg { display:block; }
.br-top a { color: var(--br-fog); font-size: 13px; text-decoration: none; }
.br-top a:hover { color: var(--br-paper); }

/* hero */
.br-hero h1 { color: var(--br-paper); font-size: clamp(40px, 6vw, 64px); font-weight: 510; line-height: 1.05;
  letter-spacing: -0.03em; margin: 24px 0 16px; }
.br-hero p { color: var(--br-fog); font-size: 17px; margin: 0 0 8px; }

/* ring */
.br-ring-wrap { position: relative; display: grid; place-items: center; min-height: 380px; overflow: hidden; }
.br-glow { position:absolute; width: 420px; height: 420px; border-radius: 50%;
  background: radial-gradient(circle, #6366f12e 0%, #02b8cc1a 40%, transparent 70%); filter: blur(8px); }
.br-ring { position: relative; width: 320px; height: 320px; animation: br-spin 60s linear infinite; }
.br-core { position: absolute; width: 72px; height: 72px; border-radius: 50%; display:grid; place-items:center;
  background: radial-gradient(circle, #02b8cc33, transparent 70%); color: var(--br-fog); }
@keyframes br-spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .br-ring, #br-go { animation: none !important; } }

/* controls */
#br-go { background-image: linear-gradient(110deg, #01717d 0%, #4f46e5 33%, #6f45c8 66%, #01717d 100%) !important;
  background-size: 200% 100% !important; animation: br-flow 10s linear infinite; border: 0 !important;
  box-shadow: inset 0 1px 0 rgb(255 255 255 / 25%) !important; font-weight: 510; letter-spacing: -0.011em; }
#br-go:hover { filter: brightness(1.08); }
@keyframes br-flow { to { background-position: 200% 0; } }
#br-slider input[type=range] { accent-color: var(--br-paper); }

/* results */
.br-summary { display:flex; gap: 16px; align-items: baseline; flex-wrap: wrap; margin: 8px 0 4px; }
.br-summary__bpm { color: var(--br-paper); font-size: 24px; letter-spacing: -0.012em; }
.br-summary__bpm b { font-weight: 510; }
.br-summary__sub { color: var(--br-fog); font-size: 14px; }
.br-note, .br-message { color: var(--br-ash); font-size: 13px; margin: 0 0 16px; }
.br-message { color: var(--br-fog); font-size: 15px; }
.br-card { background: var(--br-carbon); border-radius: 12px; box-shadow: inset 0 0 0 1px var(--br-graphite);
  padding: 14px 16px; margin: 10px 0; transition: background-color .2s; }
.br-card:hover { background: var(--br-obsidian); }
.br-card__row { display:flex; justify-content: space-between; gap: 16px; align-items: flex-start; }
.br-card__info { min-width: 0; }
.br-card__title { display:block; color: var(--br-paper); font-size: 16px; font-weight: 510; letter-spacing: -0.011em;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.br-card__rank { color: var(--br-ash); font-size: 12px; font-weight: 400; margin-right: 6px; }
.br-card__artist { display:block; color: var(--br-fog); font-size: 14px; }
.br-card__meta { display:inline-block; margin-top: 8px; color: var(--br-fog); font-size: 12px; line-height: 20px;
  background: rgb(255 255 255 / 5%); border-radius: 4px; padding: 0 6px; }
.br-card__meta:empty { display: none; }
.br-card__pop { display:block; margin-top: 6px; color: var(--br-ash); font-size: 12px; }
.br-hit { color: var(--br-green); font-weight: 510; }
.br-played { border: 1px solid rgb(255 255 255 / 14%); border-radius: 12px; padding: 14px 16px; margin: 12px 0 4px;
  background: rgb(255 255 255 / 3%); }
.br-played__label { color: var(--br-ash); font-size: 11px; letter-spacing: .08em; text-transform: uppercase; margin: 14px 0 6px; }
.br-played > .br-played__label { margin-top: 0; }
.br-played__compare { color: var(--br-mist); font-size: 14px; margin: 10px 0 8px; }
.br-card__side { display:grid; gap: 10px; justify-items: end; white-space: nowrap; }
.br-card__badges { display:flex; gap: 8px; }
.br-badge { display:inline-flex; align-items:center; border-radius: 4px; background: rgb(255 255 255 / 5%);
  color: var(--br-fog); padding: 0 6px; font-size: 12px; line-height: 20px; font-weight: 400; }
.br-badge--green { background: rgb(39 166 68 / 15%); color: var(--br-green); }
.br-card__match { display:flex; align-items:center; gap: 8px; }
.br-card__score { color: var(--br-mist); font-size: 12px; }
.br-bar { display:block; width: 72px; height: 4px; border-radius: 9999px; background: var(--br-graphite); overflow:hidden; }
.br-bar > i { display:block; height: 100%; border-radius: inherit;
  background: linear-gradient(90deg, var(--br-teal), var(--br-iris), var(--br-lav)); }
.br-card__player { margin-top: 12px; border-radius: 12px; border: 0; }

/* about */
.br-about { margin-top: 64px; padding-top: 8px; }
.br-about h2 { color: var(--br-paper); font-size: 28px; font-weight: 400; letter-spacing: -0.012em; margin: 0 0 24px; }
.br-about__grid { display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 40px; }
.br-about__grid div { border-top: 1px solid var(--br-graphite); padding-top: 16px; }
.br-about h3 { color: var(--br-paper); font-size: 15px; font-weight: 510; margin: 0 0 8px; }
.br-about p { color: var(--br-fog); font-size: 15px; line-height: 1.6; margin: 0; }
.br-foot { color: var(--br-ash); font-size: 12px; margin: 32px 0 16px; }
@media (max-width: 640px) {
  .br-ring-wrap { min-height: 260px; }
  .br-ring { width: 220px; height: 220px; }
  .br-glow { width: 300px; height: 300px; }
  .br-card__row { flex-direction: column; gap: 8px; }
  .br-card__side { justify-items: start; }
  .br-card__title { white-space: normal; }
}
.br-foot a { color: var(--br-fog); }
"""

LOGO = ("<svg width='18' height='18' viewBox='0 0 18 18' aria-hidden='true'>"
        "<rect x='1' y='7' width='2' height='4' rx='1' fill='#02b8cc'/><rect x='5' y='4' width='2' height='10' rx='1' fill='#6366f1'/>"
        "<rect x='9' y='1' width='2' height='16' rx='1' fill='#fff'/><rect x='13' y='5' width='2' height='8' rx='1' fill='#8b5cf6'/></svg>")
MIC = ("<svg width='24' height='24' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.5' aria-hidden='true'>"
       "<rect x='9' y='3' width='6' height='11' rx='3'/><path d='M5 11a7 7 0 0 0 14 0M12 18v3'/></svg>")

HEADER = (f"<div class='br-top'><div class='br-brand'>{LOGO}<span>Beat Recommender</span></div>"
          "<a href='https://github.com/Akshaya2612/Beat-Recommender' target='_blank' rel='noopener'>GitHub</a></div>")
HERO = ("<div class='br-hero'><h1>Hear it.<br>Find more like it.</h1>"
        "<p>Play a song near your mic for 10–15 seconds, or upload a clip. "
        "We match it on sound alone.</p></div>")
def _ring_svg(n=96):
    """Tick marks on a circle, colored teal -> iris -> lavender, a quiet nod to the web app's visualizer."""
    import math
    ticks = []
    for i in range(n):
        a = 2 * math.pi * i / n
        length = 14 + 8 * (0.5 + 0.5 * math.sin(3 * a)) * (0.6 + 0.4 * math.cos(7 * a))
        r0, r1 = 128, 128 + length
        x0, y0, x1, y1 = (160 + r * f for r in (r0, r1) for f in (math.cos(a), math.sin(a)))
        ticks.append(f"<line x1='{x0:.1f}' y1='{y0:.1f}' x2='{x1:.1f}' y2='{y1:.1f}'/>")
    return ("<svg class='br-ring' viewBox='0 0 320 320' aria-hidden='true'><defs>"
            "<linearGradient id='br-g' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#02b8cc'/>"
            "<stop offset='.55' stop-color='#6366f1'/><stop offset='1' stop-color='#8b5cf6'/></linearGradient></defs>"
            f"<g stroke='url(#br-g)' stroke-width='3.2' stroke-linecap='round' opacity='.9'>{''.join(ticks)}</g></svg>")


RING = (f"<div class='br-ring-wrap' aria-hidden='true'><div class='br-glow'></div>{_ring_svg()}"
        f"<div class='br-core'>{MIC}</div></div>")
ABOUT = f"""<section class='br-about'><h2>About this project</h2><div class='br-about__grid'>
  <div><h3>A class project</h3><p>Built for Fundamentals of Machine Learning (UW MSIS 510).
     Non-commercial research and education work, not a product.</p></div>
  <div><h3>How it matches</h3><p>MERT audio embeddings turn your clip into numbers. We look for the nearest
     of {index.ntotal:,} songs by sound; the slider then lets tempo re-rank the closest ones.</p></div>
  <div><h3>Your clip</h3><p>It is used only to compute the match. Previews play through Spotify's own
     embedded player.</p></div></div>
  <p class='br-foot'><a href='https://github.com/Akshaya2612/Beat-Recommender' target='_blank' rel='noopener'>Source on GitHub</a>
     · Datasets keep their own licenses (embeat is CC BY-NC 4.0).</p></section>"""

with gr.Blocks(title="Beat Recommender (stage 4)", theme=THEME, css=CSS) as demo:
    gr.HTML(HEADER)
    with gr.Row(equal_height=False):
        with gr.Column(scale=6, min_width=280):
            gr.HTML(HERO)
            audio = gr.Audio(sources=["microphone", "upload"], type="filepath", label="Your clip")
            slider = gr.Slider(0, TEMPO_MAX, value=round(min(TEMPO_WEIGHT, TEMPO_MAX), 2), step=0.05,
                               label="Sound only ◀──▶ Match tempo", elem_id="br-slider",
                               info="Left: the closest-sounding songs, whatever their tempo. Right: among those, "
                                    "favour songs at your clip's tempo (or half/double time). Starts at the "
                                    "weight chosen on validation data.")
            go = gr.Button("Find similar songs", variant="primary", size="lg", elem_id="br-go")
        with gr.Column(scale=5, min_width=280):
            gr.HTML(RING)
    out = gr.HTML()
    gr.HTML(ABOUT)
    state = gr.State(None)
    go.click(search, inputs=[audio, slider], outputs=[out, state])
    audio.stop_recording(search, inputs=[audio, slider], outputs=[out, state])
    slider.release(rerank, inputs=[state, slider], outputs=out)

if __name__ == "__main__":
    demo.launch()
