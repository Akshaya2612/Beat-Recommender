"""The free-GPU embedding notebook: same output as the Modal job, resumable,
and its encoder copy must match embed/encoder.py."""
import io
from pathlib import Path

import numpy as np
import polars as pl
import pyarrow.parquet as pq
import pytest

nbformat = pytest.importorskip("nbformat")
nbclient = pytest.importorskip("nbclient")
ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks" / "embed_free_gpu.ipynb"


def test_encoder_copy_is_current():
    nb = nbformat.read(NB, as_version=4)
    cell = next(c for c in nb.cells if c.source.startswith("%%writefile encoder.py"))
    assert cell.source.split("\n", 1)[1] == (ROOT / "embed" / "encoder.py").read_text(), \
        "run: python tools/build_embed_notebook.py"


def _run(tmp_path, blob_dir, monkeypatch):
    monkeypatch.setenv("NB_TEST_BLOB_DIR", str(blob_dir))
    monkeypatch.setenv("NB_TEST_FAKE_MODEL", "1")
    monkeypatch.chdir(tmp_path)
    nb = nbformat.read(NB, as_version=4)
    for c in nb.cells:
        if c.cell_type == "code" and c.source.lstrip().startswith("%pip"):
            c.source = "pass"
    nbclient.NotebookClient(nb, timeout=600, kernel_name="python3").execute()
    return "\n".join(o.get("text", "") for c in nb.cells if c.cell_type == "code" for o in c.get("outputs", []))


def test_embeds_new_clips_and_resumes(tmp_path, audio, monkeypatch):
    blob = tmp_path / "blob"
    (blob / "previews").mkdir(parents=True)
    for i in range(5):
        (blob / "previews" / f"new{i}.mp3").write_bytes(audio["preview30.mp3"])
    (blob / "previews" / "old0.mp3").write_bytes(audio["preview30.mp3"])
    (blob / "embeddings" / "mert").mkdir(parents=True)
    (blob / "embeddings" / "mert" / "part-modal-0000.ids").write_text("old0")   # already done on Modal

    out = _run(tmp_path, blob, monkeypatch)
    assert "6 clips available, 1 already embedded, 5 to do" in out
    parts = list((blob / "embeddings" / "mert").glob("part-*-free-*.parquet"))
    assert len(parts) == 1
    df = pl.from_arrow(pq.read_table(io.BytesIO(parts[0].read_bytes())))
    assert df.schema["vector"] == pl.Array(pl.Float32, 768)
    assert sorted(df["track_id"].unique().to_list()) == [f"new{i}" for i in range(5)]
    assert sorted(df.filter(pl.col("track_id") == "new0")["slice"].to_list()) == [-1, 0, 1, 2]

    out2 = _run(tmp_path, blob, monkeypatch)                                   # second run: nothing left
    assert "6 clips available, 6 already embedded, 0 to do" in out2
