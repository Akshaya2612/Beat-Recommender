import importlib.util
import json
import shutil
from pathlib import Path

import numpy as np
import polars as pl
import pytest

faiss = pytest.importorskip("faiss")
HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("live", HERE / "tools" / "live_listening.py")
live = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live)


def test_picks_two_blind_matches_and_skips_same_artist(tmp_path):
    rng = np.random.default_rng(0)
    n = 300
    names = [f"Song {i}" for i in range(n)]
    artists = [f"Artist {i % 40}" for i in range(n)]
    names[0], artists[0] = "Blank Space", "Taylor Swift"
    names[1], artists[1] = "Blank Space - Taylor's Version", "Taylor Swift"
    names[2], artists[2] = "Style", "Taylor Swift"                       # same artist: never a match
    names[3], artists[3] = "Blank Space (Karaoke Version)", "Sing2Piano"  # a remake: never a match
    names[4], artists[4] = "Shake It Off", "Vitamin String Quartet Tribute"
    ids = ["".join(rng.choice(list("abcdefghijklmnopqrstuv"), 22)) for _ in range(n)]
    d = tmp_path / "models"; d.mkdir()
    pl.DataFrame({"track_id": ids, "name": names, "artist": artists, "popularity": rng.integers(0, 100, n),
                  "tempo": rng.uniform(80, 160, n)}).write_parquet(d / "catalog.parquet")
    s = rng.standard_normal((n, 768)).astype(np.float32); s[2] = s[0]; s[3] = s[0]; s[4] = s[0]   # closest by sound
    s /= np.linalg.norm(s, axis=1, keepdims=True); np.save(d / "style.npy", s.astype(np.float16))
    g = rng.standard_normal((n, 128)).astype(np.float32); g /= np.linalg.norm(g, axis=1, keepdims=True)
    ix = faiss.IndexFlatIP(128); ix.add(g); faiss.write_index(ix, str(d / "index.faiss"))
    (d / "blend.json").write_text(json.dumps({"alpha_style": 0.1, "tempo_weight": 0.15}))
    qs, key = live.main(d, ["Blank Space|Taylor Swift", "Nope|Nobody"])
    assert len(qs) == 1 and qs[0]["song"] == "Blank Space"
    assert sorted(m["letter"] for m in qs[0]["matches"]) == ["A", "B"]
    assert all(m["artist"] != "Taylor Swift" for m in qs[0]["matches"])
    assert all(m["song"] not in ("Blank Space (Karaoke Version)", "Shake It Off") for m in qs[0]["matches"])
    page = (tmp_path / "live_listening.html").read_text()
    assert "raw MERT" not in page and "system" not in page.split("const QUESTIONS")[1].split(";")[0]
    assert "raw MERT" in (tmp_path / "live_listening_key.txt").read_text()
