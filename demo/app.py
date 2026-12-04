"""Beat Recommender demo: record or upload audio, get songs that sound alike.

Runs as a Hugging Face Space (Gradio, ZeroGPU). Expects in the Space:
  app.py, encoder.py (copied from embed/), requirements.txt, packages.txt
and two Space settings:
  MODEL_REPO  variable, e.g. "your-username/beat-recommender"
  HF_TOKEN    secret, a read token that can see that (private) repo

Model repo files (written by the notebook): head.pt, index.faiss, catalog.parquet,
and for the style/groove slider: style.npy, style_center.npy, blend.json.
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


class Head(nn.Module):                                # must match the notebook's Head
    def __init__(self, d_in=768, d_hidden=512, d_out=128):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_in, d_hidden), nn.GELU(), nn.Dropout(0.1),
                                 nn.Linear(d_hidden, d_out))

    def forward(self, x):
        return F.normalize(self.net(x), dim=-1)


# ------------------------------------------------------------------ assets
REQUIRED = ["head.pt", "index.faiss", "catalog.parquet"]
OPTIONAL = ["style.npy", "style_center.npy", "blend.json"]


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
TEMPO = np.array([r.get("tempo") or np.nan for r in ROWS], dtype=float)

BLEND = json.load(open(files["blend.json"])) if "blend.json" in files else None
STYLE = np.load(files["style.npy"]).astype(np.float32) if BLEND and "style.npy" in files else None
STYLE_CENTER = np.load(files["style_center.npy"]).astype(np.float32) if STYLE is not None else None
STYLE_MODEL = BLEND["style_model"] if STYLE is not None else None
ALPHA = float(BLEND["alpha_style"]) if STYLE is not None else 0.0

DEVICE = "cuda" if (os.environ.get("SPACES_ZERO_GPU") or torch.cuda.is_available()) else "cpu"
MERT = encoder.MertEncoder(device=DEVICE)
CLAP = encoder.ClapEncoder(device=DEVICE) if STYLE_MODEL == "clap" else None
print(f"ready: {index.ntotal:,} songs, encoder on {DEVICE}, "
      f"style={STYLE_MODEL or 'none'}, default style weight={ALPHA}")


# ------------------------------------------------------------------ encode
@gpu
def encode_all(mert_slices, clap_slices):
    m = MERT.encode(mert_slices)
    c = CLAP.encode(clap_slices) if clap_slices else None
    return m, c


def detect_bpm(wav, sr):
    try:
        import librosa
        t, _ = librosa.beat.beat_track(y=wav, sr=sr)
        t = float(np.atleast_1d(t)[0])
        return t if 40 <= t <= 250 else None
    except Exception:
        return None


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
    return {"groove": q_groove, "style": q_style, "bpm": detect_bpm(wav, MERT.sr),
            "n_slices": len(mert_sl)}, None


# ------------------------------------------------------------------ render
def tempo_relation(q, t, tol=0.08):
    if not q or not t or np.isnan(t):
        return None
    for mult, label in ((1.0, "same tempo"), (0.5, "half-time"), (2.0, "double-time")):
        if abs(t / (q * mult) - 1) <= tol:
            return label
    return None


def card(row, score, rank, q_bpm):
    name, artist = html.escape(str(row["name"])), html.escape(str(row["artist"]))
    meta = [html.escape(str(row.get("genre") or ""))]
    if row.get("release_year"):
        meta.append(str(row["release_year"]))
    bpm = ""
    if row.get("tempo"):
        rel = tempo_relation(q_bpm, row["tempo"])
        badge = (f" <span style='background:#2e7d3233;border-radius:6px;padding:0 6px'>✓ {rel}</span>"
                 if rel else "")
        bpm = f"<b>{row['tempo']:.0f} BPM</b>{badge}"
    embed = f"https://open.spotify.com/embed/track/{html.escape(str(row['track_id']))}"
    return f"""
    <div style="border:1px solid #8884;border-radius:12px;padding:10px 12px;margin:8px 0">
      <div style="display:flex;justify-content:space-between;gap:8px">
        <div><b>{rank}. {name}</b><br><span style="opacity:.75">{artist}</span>
             <br><span style="opacity:.6;font-size:.9em">{' · '.join(m for m in meta if m)}</span></div>
        <div style="text-align:right;font-size:.9em;white-space:nowrap">{bpm}<br>
             <span style="opacity:.7">similarity {score:.2f}</span></div>
      </div>
      <iframe src="{embed}" width="100%" height="80" frameborder="0" loading="lazy"
              allow="encrypted-media" style="margin-top:6px;border-radius:8px"></iframe>
    </div>"""


def rank(q, groove_weight):
    if q["style"] is not None:
        a = 1.0 - float(groove_weight)
        scores = a * (STYLE @ q["style"]) + (1 - a) * (GROOVE @ q["groove"])
    else:
        scores = GROOVE @ q["groove"]
    top = np.argpartition(-scores, TOP_K)[:TOP_K]
    top = top[np.argsort(-scores[top])]
    return top, scores[top]


def render(q, groove_weight):
    ids, scores = rank(q, groove_weight)
    bpm = q["bpm"]
    matched = sum(1 for i in ids if tempo_relation(bpm, TEMPO[i]))
    used = "1 ten-second slice" if q["n_slices"] == 1 else f"{q['n_slices']} ten-second slices"
    head_html = (f"<div style='font-size:1.1em'>Your clip: <b>~{bpm:.0f} BPM</b> · "
                 f"{matched}/{TOP_K} matches share its tempo (or half/double)</div>" if bpm
                 else "<div>Your clip: tempo not detected</div>")
    mix = (f" · mix: {100 - round(100 * groove_weight)}% style / {round(100 * groove_weight)}% groove"
           if q["style"] is not None else "")
    header = head_html + f"<p style='opacity:.65'>Matched {used} against {index.ntotal:,} songs{mix}.</p>"
    return header + "".join(card(ROWS[i], float(s), r + 1, bpm) for r, (i, s) in enumerate(zip(ids, scores)))


def search(audio_path, groove_weight):
    if not audio_path:
        return "<p>Record or upload a clip first.</p>", None
    q, seconds = query_vectors(Path(audio_path).read_bytes())
    if q is None:
        return (f"<p>That clip is {seconds:.1f} s. Record at least {MIN_SECONDS} seconds "
                f"(10–15 is best).</p>"), None
    return render(q, groove_weight), q


def rerank(q, groove_weight):
    if q is None:
        return gr.update()
    return render(q, groove_weight)


# ---------------------------------------------------------------------- UI
with gr.Blocks(title="Beat Recommender") as demo:
    gr.Markdown("# Beat Recommender\nPlay a song near your mic (10–15 seconds) or upload a file, "
                "and find songs that **sound** alike, from audio alone.")
    audio = gr.Audio(sources=["microphone", "upload"], type="filepath", label="Your clip")
    slider = gr.Slider(0, 1, value=round(1 - ALPHA, 2), step=0.05, visible=STYLE is not None,
                       label="Style ◀──▶ Groove",
                       info="Left: overall sound and genre. Right: rhythm and feel (tempo-driven, "
                            "more robust to mic noise). Starts at the mix chosen on validation data.")
    go = gr.Button("Find similar songs", variant="primary")
    out = gr.HTML()
    state = gr.State(None)
    go.click(search, inputs=[audio, slider], outputs=[out, state])
    audio.stop_recording(search, inputs=[audio, slider], outputs=[out, state])
    slider.release(rerank, inputs=[state, slider], outputs=out)

if __name__ == "__main__":
    demo.launch()
