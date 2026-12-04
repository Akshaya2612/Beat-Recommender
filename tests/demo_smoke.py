"""Manual smoke test for demo/app.py with a stand-in MERT. Needs model files from a
notebook run:  LOCAL_ASSETS=path/to/out python tests/demo_smoke.py <audio files...>"""
import os, sys, numpy as np, importlib
os.environ.setdefault("LOCAL_ASSETS", "out")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "embed"))
import encoder
class FakeMert:
    name, sr, dim = "mert", 24000, 768
    def __init__(self, device="cpu"): self.device = device
    def encode(self, batch):
        assert all(len(b) == 240000 for b in batch)
        return np.random.default_rng(len(batch)).standard_normal((len(batch), 768)).astype(np.float32)
encoder.MertEncoder = FakeMert
sys.path.insert(0, os.path.join(ROOT, "demo"))
import app
for f in sys.argv[1:]:
    out = app.search(f)
    n = out.count("<iframe")
    print(f"{f:14s} -> {n} results | {out[:110].strip()!r}")
print(app.search(None))
# the UI builds and serves
import gradio as gr, threading, time, urllib.request
app.demo.launch(server_port=7861, prevent_thread_lock=True, quiet=True)
time.sleep(2)
print("UI HTTP status:", urllib.request.urlopen("http://127.0.0.1:7861/").status)
app.demo.close()
