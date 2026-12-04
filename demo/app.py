"""Beat Recommender demo: record or upload audio, get songs that sound alike.

Runs as a Hugging Face Space (Gradio, ZeroGPU). Expects in the Space:
  app.py, encoder.py (copied from embed/), requirements.txt, packages.txt
and two Space settings:
  MODEL_REPO  variable, e.g. "your-username/beat-recommender" (holds head.pt, index.faiss, catalog.parquet)
  HF_TOKEN    secret, a read token that can see that (private) repo
"""
import html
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


def model_files():
    local = os.environ.get("LOCAL_ASSETS")            # for testing without the Hub
    names = ["head.pt", "index.faiss", "catalog.parquet"]
    if local:
        return {n: str(Path(local) / n) for n in names}
    from huggingface_hub import hf_hub_download
    repo = os.environ["MODEL_REPO"]
    return {n: hf_hub_download(repo, n, token=os.environ.get("HF_TOKEN")) for n in names}


files = model_files()
ck = torch.load(files["head.pt"], map_location="cpu", weights_only=False)
head = Head(d_in=ck["d_in"], d_out=ck["d_out"])
head.load_state_dict(ck["state_dict"])
head.eval()
MU, SIGMA = ck["mu"].astype(np.float32), ck["sigma"].astype(np.float32)
index = faiss.read_index(files["index.faiss"])
catalog = pl.read_parquet(files["catalog.parquet"])

DEVICE = "cuda" if (os.environ.get("SPACES_ZERO_GPU") or torch.cuda.is_available()) else "cpu"
ENC = encoder.MertEncoder(device=DEVICE)
print(f"ready: {index.ntotal:,} songs, encoder on {DEVICE}")


@gpu
def mert_vectors(slices):
    return ENC.encode(slices)                          # [n_slices, 768]


def query_vector(wav):
    slices = encoder.slices(encoder.window(wav, ENC.sr), ENC.sr)
    raw = mert_vectors(slices)
    with torch.no_grad():
        z = head(torch.from_numpy((raw - MU) / SIGMA))
    q = F.normalize(z.mean(0, keepdim=True), dim=-1)  # same recipe as catalog songs
    return q.numpy().astype(np.float32), len(slices)


def card(row, score, rank):
    name, artist = html.escape(str(row["name"])), html.escape(str(row["artist"]))
    meta = [html.escape(str(row.get("genre") or ""))]
    if row.get("tempo"):
        meta.append(f"{row['tempo']:.0f} BPM")
    if row.get("release_year"):
        meta.append(str(row["release_year"]))
    embed = f"https://open.spotify.com/embed/track/{html.escape(str(row['track_id']))}"
    return f"""
    <div style="border:1px solid #8884;border-radius:12px;padding:10px 12px;margin:8px 0">
      <div style="display:flex;justify-content:space-between;gap:8px">
        <div><b>{rank}. {name}</b><br><span style="opacity:.75">{artist}</span>
             <br><span style="opacity:.6;font-size:.9em">{' · '.join(m for m in meta if m)}</span></div>
        <div style="font-size:.9em;opacity:.8;white-space:nowrap">similarity {score:.2f}</div>
      </div>
      <iframe src="{embed}" width="100%" height="80" frameborder="0" loading="lazy"
              allow="encrypted-media" style="margin-top:6px;border-radius:8px"></iframe>
    </div>"""


def search(audio_path):
    if not audio_path:
        return "<p>Record or upload a clip first.</p>"
    wav = encoder.decode(Path(audio_path).read_bytes(), ENC.sr)
    if len(wav) < MIN_SECONDS * ENC.sr:
        return f"<p>That clip is {len(wav) / ENC.sr:.1f} s. Record at least {MIN_SECONDS} seconds (10–15 is best).</p>"
    q, n_slices = query_vector(wav)
    scores, ids = index.search(q, TOP_K)
    rows = catalog[ids[0].tolist()].to_dicts()
    used = "1 ten-second slice" if n_slices == 1 else f"{n_slices} ten-second slices"
    header = f"<p style='opacity:.7'>Matched using {used} of your audio, against {index.ntotal:,} songs.</p>"
    return header + "".join(card(r, float(s), i + 1) for i, (r, s) in enumerate(zip(rows, scores[0])))


with gr.Blocks(title="Beat Recommender") as demo:
    gr.Markdown("# Beat Recommender\nPlay a song near your mic (10–15 seconds) or upload a file, "
                "and find songs that **sound** alike, from audio alone.")
    audio = gr.Audio(sources=["microphone", "upload"], type="filepath", label="Your clip")
    go = gr.Button("Find similar songs", variant="primary")
    out = gr.HTML()
    go.click(search, inputs=audio, outputs=out)
    audio.stop_recording(search, inputs=audio, outputs=out)

if __name__ == "__main__":
    demo.launch()
