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
    modal run --detach embed_modal.py --augment       # degraded copies for training (head v2)
    modal run --detach embed_modal.py --bpm           # librosa BPM of every preview (CPU only), all batches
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


# CPU-only image for the BPM job: no torch, no GPU.
bpm_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("ffmpeg")
    .pip_install("numpy<2", "scipy<1.14", "librosa==0.10.2.post1", "pyarrow==17.0.0",
                 "azure-storage-blob")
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



AUG_CONDITIONS = ["noise", "room", "phone", "all"]


def _aug_seed(tid: str, cond: str) -> int:
    import hashlib
    return int(hashlib.md5(f"aug-{tid}-{cond}".encode()).hexdigest()[:8], 16)


@app.function(
    image=image, gpu="L4", cpu=4.0, memory=16384, secrets=[azure],
    volumes={"/cache": hf_cache}, timeout=3 * 3600, max_containers=4,
    retries=modal.Retries(max_retries=2, initial_delay=10.0),
)
def augment_shard(model: str, part: str, track_ids: list) -> int:
    """Degraded 10 s copies (noise, room, phone, all) of each song, for
    training the head to ignore recording conditions.
    Writes embeddings/augmented/<model>/part-<part>.parquet: track_id | condition | vector."""
    import sys

    sys.path.insert(0, "/root/app")
    import encoder
    import numpy as np
    import pyarrow as pa
    import pyarrow.parquet as pq

    if model not in _ENC:
        _ENC[model] = encoder.load(model, device="cuda")
        hf_cache.commit()
    enc = _ENC[model]
    cc = _container_client()

    def fetch(tid):
        try:
            wav = encoder.decode(cc.download_blob(f"previews/{tid}.mp3").readall(), enc.sr)
            if len(wav) < enc.sr * 12:
                return tid, None
            return tid, [encoder.degrade(wav, enc.sr, c, seed=_aug_seed(tid, c)) for c in AUG_CONDITIONS]
        except Exception as e:  # noqa: BLE001
            print(f"skip {tid}: {e}")
            return tid, None

    with ThreadPoolExecutor(8) as pool:
        got = [(t, q) for t, q in pool.map(fetch, track_ids) if q]
    vecs = encoder.encode_many(enc, [[q] for _, qs in got for q in qs])
    flat = np.concatenate(vecs).astype(np.float32)
    ids = [t for t, qs in got for _ in qs]
    conds = [c for _ in got for c in AUG_CONDITIONS]

    table = pa.table({
        "track_id": pa.array(ids, pa.string()),
        "condition": pa.array(conds, pa.string()),
        "vector": pa.FixedSizeListArray.from_arrays(pa.array(flat.ravel()), enc.dim),
    })
    buf = io.BytesIO()
    pq.write_table(table, buf, compression="zstd")
    cc.upload_blob(f"embeddings/augmented/{model}/part-{part}.parquet", buf.getvalue(), overwrite=True)
    cc.upload_blob(f"embeddings/augmented/{model}/part-{part}.ids",
                   "\n".join(t for t, _ in got).encode(), overwrite=True)
    print(f"augment part {part}: {len(got)}/{len(track_ids)} songs x {len(AUG_CONDITIONS)} conditions")
    return len(got)


@app.function(image=image, secrets=[azure], timeout=12 * 3600)
def run_augment(model: str = "mert", n: int = 50000, shard_size: int = 1000, seed: int = 7):
    """Pick n random songs (same sample every run) and make degraded copies of
    those not done yet. The notebook uses only the ones by training artists."""
    import random

    cc = _container_client()
    available = sorted(
        b.name[len("previews/"):-len(".mp3")]
        for b in cc.list_blobs(name_starts_with="previews/") if b.name.endswith(".mp3")
    )
    sample = random.Random(seed).sample(available, min(n, len(available)))
    done = set()
    for b in cc.list_blobs(name_starts_with=f"embeddings/augmented/{model}/"):
        if b.name.endswith(".ids"):
            done.update(cc.download_blob(b.name).readall().decode().split())
    pending = [t for t in sample if t not in done]
    print(f"augment {model}: sample {len(sample)}, already done {len(done)}, to do {len(pending)}")
    if not pending:
        return
    run = time.strftime("%Y%m%d-%H%M%S")
    shards = [pending[i:i + shard_size] for i in range(0, len(pending), shard_size)]
    total = 0
    for r in augment_shard.starmap([(model, f"{run}-{i:04d}", s) for i, s in enumerate(shards)],
                                   return_exceptions=True):
        if isinstance(r, Exception):
            print(f"shard failed (picked up on the next run): {r}")
        else:
            total += r
    print(f"done: {total} songs augmented this run")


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


# ------------------------------------------------------------------ BPM (CPU)
# Folders with <track_id>.mp3 previews: batches 1-2 (previews/) and batch 3, 1980-99 (santiago-copy/previews/).
PREVIEW_PREFIXES = "previews/,santiago-copy/previews/"

@app.function(
    image=bpm_image, cpu=2.0, memory=2048, secrets=[azure], timeout=3 * 3600,
    max_containers=60, retries=modal.Retries(max_retries=2, initial_delay=10.0),
)
def bpm_shard(part: str, track_ids: list) -> int:
    """librosa BPM for each preview, with the exact function the demo uses on your clip.
    `track_ids` holds track ids (read from previews/<id>.mp3) or full blob names ending in .mp3
    (e.g. santiago-copy/previews/<id>.mp3).
    Writes bpm/part-<part>.parquet (track_id, bpm; bpm is null when no beat was found)."""
    import sys

    sys.path.insert(0, "/root/app")
    import encoder
    import pyarrow as pa
    import pyarrow.parquet as pq

    cc = _container_client()

    def fetch(item):
        name = item if item.endswith(".mp3") else f"previews/{item}.mp3"
        tid = name.rsplit("/", 1)[-1][:-len(".mp3")]
        try:
            return tid, encoder.decode(cc.download_blob(name).readall(), encoder.BPM_SR)
        except Exception as e:  # noqa: BLE001
            print(f"skip {tid}: {e}")
            return tid, None

    ids, bpms = [], []
    with ThreadPoolExecutor(4) as pool:
        for tid, wav in pool.map(fetch, track_ids):
            if wav is None or len(wav) < encoder.BPM_SR * 5:
                continue
            ids.append(tid)
            bpms.append(encoder.estimate_bpm(wav, encoder.BPM_SR))
    buf = io.BytesIO()
    pq.write_table(pa.table({"track_id": pa.array(ids, pa.string()),
                             "bpm": pa.array(bpms, pa.float32())}), buf, compression="zstd")
    cc.upload_blob(f"bpm/part-{part}.parquet", buf.getvalue(), overwrite=True)
    cc.upload_blob(f"bpm/part-{part}.ids", "\n".join(ids).encode(), overwrite=True)
    print(f"bpm part {part}: {len(ids)}/{len(track_ids)} previews, "
          f"{sum(b is None for b in bpms)} without a beat")
    return len(ids)


@app.function(image=bpm_image, secrets=[azure], timeout=12 * 3600)
def run_bpm(shard_size: int = 1000, limit: int = 0, prefixes: str = PREVIEW_PREFIXES):
    """BPM for every preview not done yet, then one combined file: bpm/all.parquet.
    `prefixes`: comma-separated folders holding <track_id>.mp3 previews; the first one wins for a
    track found in two folders."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    cc = _container_client()
    available = {}                                    # track_id -> blob name
    for prefix in [p.strip().rstrip("/") + "/" for p in prefixes.split(",") if p.strip()]:
        n = 0
        for b in cc.list_blobs(name_starts_with=prefix):
            rest = b.name[len(prefix):]
            if b.name.endswith(".mp3") and "/" not in rest:
                available.setdefault(rest[:-len(".mp3")], b.name)
                n += 1
        print(f"{prefix}: {n} previews")
    done = set()
    for b in cc.list_blobs(name_starts_with="bpm/part-"):
        if b.name.endswith(".ids"):
            done.update(cc.download_blob(b.name).readall().decode().split())
    pending = [available[t] for t in sorted(available) if t not in done]
    if limit:
        pending = pending[:limit]
    print(f"bpm: {len(available)} previews, {len(done & available.keys())} already done, {len(pending)} to do")

    if pending:
        run = time.strftime("%Y%m%d-%H%M%S")
        shards = [pending[i:i + shard_size] for i in range(0, len(pending), shard_size)]
        total = 0
        for r in bpm_shard.starmap([(f"{run}-{i:04d}", s) for i, s in enumerate(shards)],
                                   return_exceptions=True):
            if isinstance(r, Exception):
                print(f"shard failed (picked up on the next run): {r}")
            else:
                total += r
        print(f"bpm this run: {total} previews")

    tables = [pq.read_table(io.BytesIO(cc.download_blob(b.name).readall()))
              for b in cc.list_blobs(name_starts_with="bpm/part-") if b.name.endswith(".parquet")]
    if not tables:
        return
    allt = pa.concat_tables(tables)
    buf = io.BytesIO()
    pq.write_table(allt, buf, compression="zstd")
    cc.upload_blob("bpm/all.parquet", buf.getvalue(), overwrite=True)
    print(f"wrote bpm/all.parquet: {allt.num_rows} songs")


@app.local_entrypoint()
def main(model: str = "mert", shard_size: int = 2000, limit: int = 0,
         robust: bool = False, augment: bool = False, bpm: bool = False,
         previews: str = PREVIEW_PREFIXES):
    if bpm:
        run_bpm.remote(1000, limit, previews)
    elif robust:
        robustness.remote(model, limit or 1500)
    elif augment:
        run_augment.remote(model, limit or 50000)
    else:
        run_all.remote(model, shard_size, limit)
