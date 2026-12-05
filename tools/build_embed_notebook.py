"""Builds notebooks/embed_free_gpu.ipynb from embed/encoder.py.

Run after changing embed/encoder.py:  python tools/build_embed_notebook.py
(tests/test_embed_notebook.py fails if the notebook's encoder copy is out of date.)
"""
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
ENCODER_SRC = (ROOT / "embed" / "encoder.py").read_text()
NB = ROOT / "notebooks" / "embed_free_gpu.ipynb"
REPO = "Akshaya2612/Beat-Recommender"

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md(f"""<a href="https://colab.research.google.com/github/{REPO}/blob/main/notebooks/embed_free_gpu.ipynb" target="_parent"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a> <a href="https://kaggle.com/kernels/welcome?src=https://github.com/{REPO}/blob/main/notebooks/embed_free_gpu.ipynb" target="_parent"><img src="https://kaggle.com/static/images/open-in-kaggle.svg" alt="Open In Kaggle"/></a>""")

md("""
# Embed previews on a free GPU (Kaggle or Colab)

Does the same job as `embed/embed_modal.py`, without Modal: reads `previews/<track_id>.mp3` from Azure,
encodes each clip with MERT (or CLAP), and writes `embeddings/<model>/part-*.parquet` + `.ids` back to
Azure in the identical format. It only embeds clips that aren't done yet, so if the session stops,
run it again and it continues.
""")

code("""
%pip install -q "transformers==4.44.2" "nnAudio==0.3.3" "huggingface_hub<1.0" azure-storage-blob pyarrow polars
""")

code("""
import shutil, subprocess
if shutil.which("ffmpeg") is None:                       # Colab and Kaggle usually have it already
    subprocess.run("apt-get -qq update && apt-get -qq install -y ffmpeg", shell=True, check=True)
print("ffmpeg:", shutil.which("ffmpeg"))
""")

cells.append(nbf.v4.new_code_cell("%%writefile encoder.py\n" + ENCODER_SRC))

code("""
import io, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np, pyarrow as pa, pyarrow.parquet as pq, torch

MODEL = "mert"        # or "clap"
PART_SIZE = 2000      # clips per output file (same as the Modal job)
LIMIT = 0             # 0 = everything pending; e.g. 200 for a quick trial

def get_secret(name):
    # Colab Secrets, Kaggle Secrets, an environment variable, or a prompt, in that order
    try:
        from google.colab import userdata
        return userdata.get(name)
    except Exception:
        pass
    try:
        from kaggle_secrets import UserSecretsClient
        return UserSecretsClient().get_secret(name)
    except Exception:
        pass
    if os.environ.get(name):
        return os.environ[name]
    from getpass import getpass
    return getpass(f"{name}: ")

class LocalContainer:
    # stand-in for Azure's ContainerClient, used only by the offline tests
    def __init__(self, root): self.root = Path(root)
    def list_blobs(self, name_starts_with=""):
        class B: pass
        out = []
        for p in sorted(self.root.rglob("*")):
            n = p.relative_to(self.root).as_posix()
            if p.is_file() and n.startswith(name_starts_with):
                b = B(); b.name = n; out.append(b)
        return out
    def download_blob(self, name):
        data = (self.root / name).read_bytes()
        class R:
            def readall(self_inner): return data
        return R()
    def upload_blob(self, name, data, overwrite=False):
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).write_bytes(data)

if os.environ.get("NB_TEST_BLOB_DIR"):
    cc = LocalContainer(os.environ["NB_TEST_BLOB_DIR"])
else:
    from azure.storage.blob import ContainerClient
    cc = ContainerClient.from_connection_string(get_secret("AZURE_CONN"), "deezer")

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print("device:", DEVICE, "| model:", MODEL)
if DEVICE == "cpu" and not os.environ.get("NB_TEST_FAKE_MODEL"):
    print("WARNING: no GPU. This works but is very slow; turn on a GPU accelerator first.")
""")

code("""
import encoder

if os.environ.get("NB_TEST_FAKE_MODEL"):
    class FakeEncoder:
        name, sr, dim = MODEL, 24000, 768
        def encode(self, batch): return np.random.rand(len(batch), self.dim).astype(np.float32)
    enc = FakeEncoder()
else:
    enc = encoder.load(MODEL, device=DEVICE)      # MERT prints a "pos_conv check" line: difference must be 0
print("encoder ready:", enc.name, enc.dim, "dims")
""")

code("""
available = sorted(b.name[len("previews/"):-len(".mp3")]
                   for b in cc.list_blobs(name_starts_with="previews/") if b.name.endswith(".mp3"))
done = set()
for b in cc.list_blobs(name_starts_with=f"embeddings/{MODEL}/"):
    if b.name.endswith(".ids"):
        done.update(cc.download_blob(b.name).readall().decode().split())
pending = [t for t in available if t not in done]
if LIMIT:
    pending = pending[:LIMIT]
parts = [pending[i:i + PART_SIZE] for i in range(0, len(pending), PART_SIZE)]
print(f"{MODEL}: {len(available):,} clips available, {len(done):,} already embedded, "
      f"{len(pending):,} to do in {len(parts)} parts")
""")

code("""
def fetch(tid):
    try:
        return tid, encoder.prepare(cc.download_blob(f"previews/{tid}.mp3").readall(), enc.sr)
    except Exception as e:
        print(f"skip {tid}: {e}")
        return tid, None

def prepare_part(ids):
    with ThreadPoolExecutor(8) as pool:
        return [(t, s) for t, s in pool.map(fetch, ids) if s]

def write_part(name, prepared, vecs):
    ids, slice_no, rows = [], [], []
    for (tid, _), v in zip(prepared, vecs):
        for i, row in enumerate(v):
            ids.append(tid); slice_no.append(i); rows.append(row)
        ids.append(tid); slice_no.append(-1); rows.append(v.mean(axis=0))
    flat = np.stack(rows).astype(np.float32)
    table = pa.table({"track_id": pa.array(ids, pa.string()), "slice": pa.array(slice_no, pa.int8()),
                      "vector": pa.FixedSizeListArray.from_arrays(pa.array(flat.ravel()), enc.dim)})
    buf = io.BytesIO(); pq.write_table(table, buf, compression="zstd")
    cc.upload_blob(f"embeddings/{MODEL}/part-{name}.parquet", buf.getvalue(), overwrite=True)
    # written last: a part only counts as done once its parquet exists
    cc.upload_blob(f"embeddings/{MODEL}/part-{name}.ids", "\\n".join(t for t, _ in prepared).encode(), overwrite=True)

RUN = time.strftime("%Y%m%d-%H%M%S") + "-free"
t_start, total = time.time(), 0
if parts:
    loader = ThreadPoolExecutor(1)                  # downloads/decodes the next part while the GPU works
    nxt = loader.submit(prepare_part, parts[0])
    for i in range(len(parts)):
        prepared = nxt.result()
        if i + 1 < len(parts):
            nxt = loader.submit(prepare_part, parts[i + 1])
        vecs = encoder.encode_many(enc, [s for _, s in prepared])
        write_part(f"{RUN}-{i:04d}", prepared, vecs)
        total += len(prepared)
        rate = total / (time.time() - t_start)
        left = sum(len(p) for p in parts[i + 1:]) / max(rate, 1e-9)
        print(f"part {i + 1}/{len(parts)}: {len(prepared)}/{len(parts[i])} clips | "
              f"{rate:.1f} clips/s | about {left / 60:.0f} min left", flush=True)
print(f"done: embedded {total:,} clips this run. Run this notebook again to confirm '0 to do'.")
""")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"] = {"accelerator": "GPU", "colab": {"provenance": []},
                  "kernelspec": {"name": "python3", "display_name": "Python 3"}}
nbf.write(nb, NB)
print("wrote", NB)
