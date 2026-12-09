"""Embed every preview in Azure that has no vector yet, on whatever machine runs it (no Modal).

Same job and the same output as `embed_modal.py` / `notebooks/embed_free_gpu.ipynb`: reads
`previews/<track_id>.mp3`, encodes each clip with `encoder.py`, writes
`embeddings/<model>/part-*.parquet` + `.ids`. Run it with the versions the catalog was embedded
with (Python 3.11, torch 2.4.1, transformers 4.44.2): `notebooks/embed_py311.ipynb` sets that up on
Colab. Needs AZURE_CONN (a storage connection string) in the environment.

    python embed_azure.py --limit 20      # quick trial
    python embed_azure.py                 # everything pending; rerun to continue after a stop
"""
import argparse
import io
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import encoder  # noqa: E402


class LocalContainer:
    """Stand-in for Azure's ContainerClient over a folder, for the offline test."""

    def __init__(self, root):
        self.root = Path(root)

    def list_blobs(self, name_starts_with=""):
        class B:
            pass
        out = []
        for p in sorted(self.root.rglob("*")):
            n = p.relative_to(self.root).as_posix()
            if p.is_file() and n.startswith(name_starts_with):
                b = B(); b.name = n; out.append(b)
        return out

    def download_blob(self, name):
        data = (self.root / name).read_bytes()

        class R:
            def readall(self_inner):
                return data
        return R()

    def upload_blob(self, name, data, overwrite=False):
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).write_bytes(data if isinstance(data, bytes) else data.encode())


def container():
    if os.environ.get("EMBED_TEST_BLOB_DIR"):
        return LocalContainer(os.environ["EMBED_TEST_BLOB_DIR"])
    from azure.storage.blob import ContainerClient
    conn = os.environ.get("AZURE_CONN", "").strip()
    if not conn:
        raise SystemExit("set AZURE_CONN to the storage connection string")
    return ContainerClient.from_connection_string(conn, os.environ.get("AZURE_CONTAINER", "deezer"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="mert")
    # Each prepared clip is 3 x 10 s of 24 kHz float32 audio, about 2.9 MB, and the next part is decoded while the
    # GPU works on this one, so two parts sit in RAM: 300 clips keep that under 2 GB on a 12 GB Colab/Kaggle VM
    # (2,000 needed about 12 GB and ran out of memory).
    ap.add_argument("--part-size", type=int, default=300)
    ap.add_argument("--limit", type=int, default=0, help="0 = everything pending")
    args = ap.parse_args()

    cc = container()
    if os.environ.get("EMBED_TEST_FAKE_MODEL"):
        class FakeEncoder:
            name, sr, dim = args.model, 24000, 768

            def encode(self, batch):
                return np.random.rand(len(batch), self.dim).astype(np.float32)
        enc, device = FakeEncoder(), "cpu"
    else:
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        if device == "cpu":
            print("WARNING: no GPU. This works but is very slow; switch the runtime to a GPU.")
        enc = encoder.load(args.model, device=device)    # MERT prints a "pos_conv check" line: difference must be 0
    print(f"encoder ready: {enc.name}, {enc.dim} dims, on {device}", flush=True)

    available = sorted(b.name[len("previews/"):-len(".mp3")]
                       for b in cc.list_blobs(name_starts_with="previews/") if b.name.endswith(".mp3"))
    done = set()
    for b in cc.list_blobs(name_starts_with=f"embeddings/{args.model}/"):
        if b.name.endswith(".ids"):
            done.update(cc.download_blob(b.name).readall().decode().split())
    pending = [t for t in available if t not in done]
    if args.limit:
        pending = pending[:args.limit]
    parts = [pending[i:i + args.part_size] for i in range(0, len(pending), args.part_size)]
    print(f"{args.model}: {len(available):,} clips available, {len(done):,} already embedded, "
          f"{len(pending):,} to do in {len(parts)} parts", flush=True)

    def fetch(tid):
        try:
            return tid, encoder.prepare(cc.download_blob(f"previews/{tid}.mp3").readall(), enc.sr)
        except Exception as e:  # noqa: BLE001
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
        cc.upload_blob(f"embeddings/{args.model}/part-{name}.parquet", buf.getvalue(), overwrite=True)
        # written last: a part only counts as done once its parquet exists
        cc.upload_blob(f"embeddings/{args.model}/part-{name}.ids",
                       "\n".join(t for t, _ in prepared).encode(), overwrite=True)

    run = time.strftime("%Y%m%d-%H%M%S") + "-py311"
    t0, total = time.time(), 0
    if parts:
        loader = ThreadPoolExecutor(1)                   # downloads/decodes the next part while the GPU works
        nxt = loader.submit(prepare_part, parts[0])
        for i in range(len(parts)):
            prepared = nxt.result()
            if i + 1 < len(parts):
                nxt = loader.submit(prepare_part, parts[i + 1])
            if prepared:
                vecs = encoder.encode_many(enc, [s for _, s in prepared])
                write_part(f"{run}-{i:04d}", prepared, vecs)
            n = len(prepared)
            del prepared                                 # free this part's audio before the next one arrives
            total += n
            rate = total / max(time.time() - t0, 1e-9)
            left = sum(len(p) for p in parts[i + 1:]) / max(rate, 1e-9)
            print(f"part {i + 1}/{len(parts)}: {n}/{len(parts[i])} clips | "
                  f"{rate:.1f} clips/s | about {left / 60:.0f} min left", flush=True)
    print(f"done: embedded {total:,} clips this run. Run again to confirm '0 to do'.")


if __name__ == "__main__":
    main()
