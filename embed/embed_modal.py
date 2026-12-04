"""Stage 2: embed every crawled preview with MERT (and optionally CLAP) on Modal.

Reads   deezer/previews/<track_id>.mp3            from Azure Blob
Writes  deezer/embeddings/<model>/part-<id>.parquet
        deezer/embeddings/<model>/part-<id>.ids    (track ids in that part)

Parquet columns: track_id (str), slice (int8: 0,1,2 = 10 s slices; -1 = mean
of the slices), vector (list<float32>, 768 for MERT / 512 for CLAP).

Incremental and safe to rerun: it skips tracks already embedded, so you can
run it while the crawl is still going and again when the crawl finishes.

Setup and usage: docs/02-embed.md. In short (from the embed/ folder):
    modal run --detach embed_modal.py                 # MERT, everything pending
    modal run --detach embed_modal.py --model clap    # optional second model
    modal run embed_modal.py --limit 200              # quick trial
    modal run embed_modal.py --robust                 # robustness experiment
"""
import io
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import modal

HERE = Path(__file__).parent
CONTAINER = os.environ.get("AZURE_CONTAINER", "deezer")

app = modal.App("beat-embeddings")
azure = modal.Secret.from_name("azure-storage")
hf_cache = modal.Volume.from_name("hf-cache", create_if_missing=True)

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("ffmpeg")
    .pip_install(
        "torch==2.4.1", "torchaudio==2.4.1",
        "transformers==4.44.2", "nnAudio==0.3.3",  # MERT's remote code needs nnAudio
        "numpy<2", "pyarrow==17.0.0", "azure-storage-blob", "scipy<1.14",
    )
    .env({"HF_HOME": "/cache/hf"})
    .add_local_file(HERE / "encoder.py", "/root/app/encoder.py")
)


def _container_client():
    from azure.storage.blob import BlobServiceClient

    conn = os.environ["AZURE_STORAGE_CONNECTION_STRING"]
    return BlobServiceClient.from_connection_string(conn).get_container_client(CONTAINER)


_ENC = {}


@app.function(
    image=image, gpu="L4", cpu=4.0, memory=16384, secrets=[azure],
    volumes={"/cache": hf_cache}, timeout=3 * 3600, max_containers=4,
    retries=modal.Retries(max_retries=2, initial_delay=10.0),
)
def embed_shard(model: str, part: str, track_ids: list) -> int:
    import sys

    sys.path.insert(0, "/root/app")
    import encoder
    import numpy as np
    import pyarrow as pa
    import pyarrow.parquet as pq

    if model not in _ENC:
        _ENC[model] = encoder.load(model, device="cuda")
        hf_cache.commit()  # keep downloaded weights for the next container
    enc = _ENC[model]
    cc = _container_client()

    def fetch_and_prepare(tid):
        try:
            data = cc.download_blob(f"previews/{tid}.mp3").readall()
            return tid, encoder.prepare(data, enc.sr)
        except Exception as e:  # noqa: BLE001
            print(f"skip {tid}: {e}")
            return tid, None

    t0 = time.time()
    with ThreadPoolExecutor(8) as pool:
        prepared = [(t, s) for t, s in pool.map(fetch_and_prepare, track_ids) if s]
    t1 = time.time()
    vecs = encoder.encode_many(enc, [s for _, s in prepared])
    t2 = time.time()

    ids, slice_no, rows = [], [], []
    for (tid, _), v in zip(prepared, vecs):
        for i, row in enumerate(v):
            ids.append(tid); slice_no.append(i); rows.append(row)
        ids.append(tid); slice_no.append(-1); rows.append(v.mean(axis=0))

    flat = np.stack(rows).astype(np.float32)
    table = pa.table({
        "track_id": pa.array(ids, pa.string()),
        "slice": pa.array(slice_no, pa.int8()),
        "vector": pa.FixedSizeListArray.from_arrays(pa.array(flat.ravel()), enc.dim),
    })
    buf = io.BytesIO()
    pq.write_table(table, buf, compression="zstd")
    cc.upload_blob(f"embeddings/{model}/part-{part}.parquet", buf.getvalue(), overwrite=True)
    # written last: a part only counts as done once its parquet exists
    done_ids = "\n".join(t for t, _ in prepared)
    cc.upload_blob(f"embeddings/{model}/part-{part}.ids", done_ids.encode(), overwrite=True)

    print(f"part {part}: {len(prepared)}/{len(track_ids)} clips | "
          f"load+decode {t1 - t0:.0f}s, encode {t2 - t1:.0f}s")
    return len(prepared)


@app.function(
    image=image, gpu="L4", cpu=4.0, memory=16384, secrets=[azure],
    volumes={"/cache": hf_cache}, timeout=3 * 3600,
)
def robustness(model: str = "mert", n: int = 1500, seed: int = 510):
    """Robustness experiment: for n random catalog songs, cut a 10 s query at a
    random offset and degrade it (noise, room echo, phone speaker, all three).
    Writes embeddings/robust/<model>.parquet: track_id | condition | vector."""
    import random
    import sys

    sys.path.insert(0, "/root/app")
    import encoder
    import numpy as np
    import pyarrow as pa
    import pyarrow.parquet as pq

    cc = _container_client()
    ids = sorted(
        b.name[len("previews/"):-len(".mp3")]
        for b in cc.list_blobs(name_starts_with="previews/") if b.name.endswith(".mp3")
    )
    pick = random.Random(seed).sample(ids, min(n, len(ids)))
    enc = encoder.load(model, device="cuda")

    def fetch(tid):
        try:
            return tid, encoder.decode(cc.download_blob(f"previews/{tid}.mp3").readall(), enc.sr)
        except Exception as e:  # noqa: BLE001
            print(f"skip {tid}: {e}")
            return tid, None

    with ThreadPoolExecutor(8) as pool:
        clips = [(t, w) for t, w in pool.map(fetch, pick) if w is not None and len(w) > enc.sr * 12]

    out_ids, conds, queries = [], [], []
    for k, (tid, wav) in enumerate(clips):
        for c in encoder.CONDITIONS:
            out_ids.append(tid); conds.append(c)
            queries.append(encoder.degrade(wav, enc.sr, c, seed=seed * 100003 + k))
    vecs = encoder.encode_many(enc, [[q] for q in queries])
    flat = np.concatenate(vecs).astype(np.float32)

    table = pa.table({
        "track_id": pa.array(out_ids, pa.string()),
        "condition": pa.array(conds, pa.string()),
        "vector": pa.FixedSizeListArray.from_arrays(pa.array(flat.ravel()), enc.dim),
    })
    buf = io.BytesIO()
    pq.write_table(table, buf, compression="zstd")
    cc.upload_blob(f"embeddings/robust/{model}.parquet", buf.getvalue(), overwrite=True)
    print(f"robustness: {len(clips)} songs x {len(encoder.CONDITIONS)} conditions written")
    return len(clips)


@app.function(image=image, secrets=[azure], timeout=12 * 3600)
def run_all(model: str = "mert", shard_size: int = 2000, limit: int = 0):
    cc = _container_client()

    available = sorted(
        b.name[len("previews/"):-len(".mp3")]
        for b in cc.list_blobs(name_starts_with="previews/")
        if b.name.endswith(".mp3")
    )
    done = set()
    for b in cc.list_blobs(name_starts_with=f"embeddings/{model}/"):
        if b.name.endswith(".ids"):
            done.update(cc.download_blob(b.name).readall().decode().split())

    pending = [t for t in available if t not in done]
    if limit:
        pending = pending[:limit]
    print(f"{model}: {len(available)} clips available, {len(done)} already embedded, "
          f"{len(pending)} to do")
    if not pending:
        return

    run = time.strftime("%Y%m%d-%H%M%S")
    shards = [pending[i:i + shard_size] for i in range(0, len(pending), shard_size)]
    args = [(model, f"{run}-{i:04d}", s) for i, s in enumerate(shards)]
    total = 0
    for n in embed_shard.starmap(args, return_exceptions=True):
        if isinstance(n, Exception):
            print(f"shard failed (will be picked up on the next run): {n}")
        else:
            total += n
    print(f"done: embedded {total} clips this run")


@app.local_entrypoint()
def main(model: str = "mert", shard_size: int = 2000, limit: int = 0, robust: bool = False):
    if robust:
        robustness.remote(model, limit or 1500)
    else:
        run_all.remote(model, shard_size, limit)
