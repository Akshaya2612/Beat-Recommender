"""Smoke test for demo/app.py with a stand-in MERT (no model download).
Needs model files from a notebook run:
    LOCAL_ASSETS=path/to/out python tests/demo_smoke.py clip1.mp3 clip2.webm ..."""
import os
import re
import sys

import numpy as np

os.environ.setdefault("LOCAL_ASSETS", "out")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "embed"))
import encoder  # noqa: E402


class FakeMert:
    name, sr, dim = "mert", 24000, 768

    def __init__(self, device="cpu"):
        self.device = device

    def encode(self, batch):
        assert all(len(b) == 240000 for b in batch)
        return np.stack([np.random.default_rng(int(abs(b).sum() * 1000) % 2**32).standard_normal(768)
                         for b in batch]).astype(np.float32)


encoder.MertEncoder = FakeMert
sys.path.insert(0, os.path.join(ROOT, "demo"))
import app  # noqa: E402

print("slider visible:", app.STYLE is not None, "| default groove weight:", round(1 - app.ALPHA, 2))
for f in sys.argv[1:]:
    html_out, q = app.search(f, 1 - app.ALPHA)
    titles = re.findall(r"<b>\d+\. ([^<]+)</b>", html_out)
    bpm = re.search(r"Your clip: <b>~(\d+) BPM", html_out)
    print(f"{os.path.basename(f):16s} -> {len(titles)} results | clip BPM: {bpm.group(1) if bpm else 'n/a'} | "
          f"✓ badges: {html_out.count('✓')}")
    if q is not None and app.STYLE is not None:
        a = re.findall(r"<b>\d+\. ([^<]+)</b>", app.rerank(q, 0.0))
        b = re.findall(r"<b>\d+\. ([^<]+)</b>", app.rerank(q, 1.0))
        print(f"{'':16s}    slider all-style vs all-groove: {len(set(a) & set(b))}/10 songs in common")
print(app.search(None, 0.5)[0])

import time, urllib.request  # noqa: E402,E401
app.demo.launch(server_port=7862, prevent_thread_lock=True, quiet=True)
time.sleep(2)
print("UI HTTP status:", urllib.request.urlopen("http://127.0.0.1:7862/").status)
app.demo.close()
