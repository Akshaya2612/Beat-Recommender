"""Runs notebooks/heard_alike.ipynb end to end on a small fake model repo: no network, no Hugging Face.

The fake catalog has a planted answer: songs whose vectors sit close together share a popularity
level, so the sound-alike correlation must come out clearly above random.
"""
import json
import re
from pathlib import Path

import numpy as np
import pytest

pl = pytest.importorskip("polars")
faiss = pytest.importorskip("faiss")
nbformat = pytest.importorskip("nbformat")
nbclient = pytest.importorskip("nbclient")
pytest.importorskip("scipy")

ROOT = Path(__file__).resolve().parents[1]


def fake_repo(d, n=3000, seed=0):
    rng = np.random.default_rng(seed)
    centers = rng.normal(size=(30, 128)).astype(np.float32)
    cluster = rng.integers(0, 30, n)
    z = centers[cluster] + 0.3 * rng.normal(size=(n, 128)).astype(np.float32)
    z /= np.linalg.norm(z, axis=1, keepdims=True)
    index = faiss.IndexFlatIP(128)
    index.add(z)
    faiss.write_index(index, str(d / "index.faiss"))
    style = z[:, :64].repeat(12, axis=1)
    style /= np.linalg.norm(style, axis=1, keepdims=True)
    np.save(d / "style.npy", style.astype(np.float16))
    json.dump({"alpha_style": 0.1}, open(d / "blend.json", "w"))
    level = rng.uniform(0, 1, 30)                       # each sound cluster has its own popularity level
    names = [f"Song {i}" for i in range(n)]
    names[5] = "Song 4 (Karaoke Version)"                # a remake: never used as a neighbour
    pl.DataFrame({
        "track_id": [f"t{i}" for i in range(n)],
        "name": names,
        "artist": [f"Artist {i % 400}" for i in range(n)],
        "genre": rng.choice(["pop", "rock", "latin"], n).tolist(),
        "release_year": rng.integers(1980, 2026, n).tolist(),
        "popularity": (level[cluster] + 0.1 * rng.normal(size=n)).round(3).tolist(),
    }).write_parquet(d / "catalog.parquet")


def test_heard_alike_notebook_runs(tmp_path, monkeypatch):
    data = tmp_path / "repo"
    data.mkdir()
    fake_repo(data)
    nb = nbformat.read(ROOT / "notebooks" / "heard_alike.ipynb", as_version=4)
    monkeypatch.setenv("HEARD_ALIKE_TEST_DATA", str(data))
    monkeypatch.chdir(tmp_path)
    nbclient.NotebookClient(nb, timeout=600, kernel_name="python3").execute()

    printed = "\n".join(o.get("text", "") for c in nb.cells if c.cell_type == "code" for o in c.get("outputs", []))
    m = re.search(r"export const heardAlike = (\{.*?\n\});", printed, re.S)
    assert m, printed[-2000:]
    block = json.loads(m.group(1))
    assert block["songs"] > 2000 and len(block["curve"]) == 10
    assert block["spearman"]["sound"] > 0.5 > abs(block["spearman"]["random"])
    assert block["spearmanCi"]["sound"][0] <= block["spearman"]["sound"] <= block["spearmanCi"]["sound"][1]
    assert (tmp_path / "heard_alike_examples.csv").exists()
    assert "Karaoke" not in (tmp_path / "heard_alike_examples.csv").read_text().split("sounds like", 1)[1]
