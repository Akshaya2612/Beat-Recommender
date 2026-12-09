"""Runs notebooks/stage5_hidden_gems.ipynb end to end on synthetic data in the real file layout."""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

nbformat = pytest.importorskip("nbformat")
nbclient = pytest.importorskip("nbclient")
pytest.importorskip("sklearn")

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.slow
def test_hidden_gems_notebook(tmp_path, monkeypatch):
    data = tmp_path / "fake"
    subprocess.run([sys.executable, str(ROOT / "tests" / "make_fake_gems_data.py"), str(data)], check=True)
    monkeypatch.setenv("NB_TEST_DATA", str(data))
    monkeypatch.chdir(tmp_path)
    nb = nbformat.read(ROOT / "notebooks" / "stage5_hidden_gems.ipynb", as_version=4)
    for c in nb.cells:
        if c.cell_type == "code" and c.source.lstrip().startswith("%pip"):
            c.source = "pass"
    nbclient.NotebookClient(nb, timeout=600, kernel_name="python3").execute()

    s = json.load(open(tmp_path / "out" / "hidden_gems_summary.json"))
    assert s["batch"] == 5 and s["songs"] == 384 and s["functional"] == 8    # 400 selected, 16 without a preview (never embedded); 8 sleep tracks left
    assert set(s["separation_auc"]) == {"music only", "with functional audio"}
    gems = pd.read_csv(tmp_path / "out" / "hidden_gems.csv")
    assert len(gems) == max(s["gems"], 50) and gems["hits_in_top10"].is_monotonic_decreasing
    assert not gems["track_name"].str.contains("Rain Sounds").any()
    assert (tmp_path / "out" / "hidden_gems_hist.png").exists()
