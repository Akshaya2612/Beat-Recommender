"""Runs the whole training notebook on synthetic data in the real file layout."""
import subprocess
import sys
from pathlib import Path

import pytest

nbformat = pytest.importorskip("nbformat")
nbclient = pytest.importorskip("nbclient")
pytest.importorskip("torch")
pytest.importorskip("faiss")
pytest.importorskip("sklearn")

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.slow
def test_notebook_end_to_end(tmp_path, monkeypatch):
    data = tmp_path / "fake"
    subprocess.run([sys.executable, str(ROOT / "tests" / "make_fake_data.py"), str(data)], check=True)
    monkeypatch.setenv("NB_TEST_DATA", str(data))
    monkeypatch.chdir(tmp_path)

    nb = nbformat.read(ROOT / "notebooks" / "stage3_train_evaluate.ipynb", as_version=4)
    for c in nb.cells:                                   # skip the %pip install cell
        if c.cell_type == "code" and c.source.lstrip().startswith("%pip"):
            c.source = "pass"
    nbclient.NotebookClient(nb, timeout=900, kernel_name="python3").execute()

    out = tmp_path / "out"
    for f in ["head.pt", "index.faiss", "style.npy", "style_center.npy", "blend.json", "catalog.parquet",
              "results.csv", "robustness.csv", "listening_test.csv", "listening_key.csv", "genre_audit.csv"]:
        assert (out / f).exists(), f
