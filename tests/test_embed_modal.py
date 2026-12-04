import io

import numpy as np
import polars as pl
import pyarrow.parquet as pq
import pytest

pytest.importorskip("modal")
import embed_modal as em  # noqa: E402
import encoder  # noqa: E402


class FakeModel:
    name, sr, dim = "mert", 24000, 768

    def encode(self, batch):
        return np.random.rand(len(batch), self.dim).astype(np.float32)


class NoVolume:
    def commit(self):
        pass


@pytest.fixture
def patched(blob, audio, monkeypatch):
    for i in range(3):
        blob.store[f"previews/trk{i}.mp3"] = audio["preview30.mp3"]
    monkeypatch.setattr(em, "_container_client", lambda: blob)
    monkeypatch.setattr(encoder, "load", lambda name, device="cpu": FakeModel())
    monkeypatch.setattr(em, "hf_cache", NoVolume())
    em._ENC.clear()
    return blob


def test_shard_output_and_missing_clip(patched):
    n = em.embed_shard._raw_f_("mert", "t-0000", ["trk0", "trk1", "trk2", "missing"])
    assert n == 3
    df = pl.from_arrow(pq.read_table(io.BytesIO(patched.store["embeddings/mert/part-t-0000.parquet"])))
    assert df.schema["vector"] == pl.Array(pl.Float32, 768)
    assert sorted(df.filter(pl.col("track_id") == "trk0")["slice"].to_list()) == [-1, 0, 1, 2]
    v = df.filter(pl.col("track_id") == "trk0").sort("slice")["vector"].to_numpy()
    v = np.stack(v) if v.dtype == object else v
    assert np.allclose(v[0], v[1:].mean(0))                       # slice -1 is the mean
    ids = patched.store["embeddings/mert/part-t-0000.ids"].decode().split()
    assert ids == ["trk0", "trk1", "trk2"]                        # 'missing' not marked done


def test_robustness_output(patched, audio):
    patched.store["previews/short.mp3"] = audio["short4.wav"]   # too short: skipped
    n = em.robustness._raw_f_("mert", 10, 510)
    df = pl.from_arrow(pq.read_table(io.BytesIO(patched.store["embeddings/robust/mert.parquet"])))
    assert n == 3 and df.height == 3 * len(encoder.CONDITIONS)
    assert sorted(df["condition"].unique().to_list()) == sorted(encoder.CONDITIONS)


def test_augment_shard(patched, audio):
    patched.store["previews/short.mp3"] = audio["short4.wav"]       # too short: skipped
    n = em.augment_shard._raw_f_("mert", "a-0000", ["trk0", "trk1", "short", "missing"])
    df = pl.from_arrow(pq.read_table(io.BytesIO(patched.store["embeddings/augmented/mert/part-a-0000.parquet"])))
    assert n == 2 and df.height == 2 * len(em.AUG_CONDITIONS)
    assert sorted(df["condition"].unique().to_list()) == sorted(em.AUG_CONDITIONS)
    assert patched.store["embeddings/augmented/mert/part-a-0000.ids"].decode().split() == ["trk0", "trk1"]
