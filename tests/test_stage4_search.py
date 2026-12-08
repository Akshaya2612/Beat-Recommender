"""Runs the new stage-4 sections (16-18) on a tiny fake catalog: no GPU, no Azure, no network."""
import importlib.util
import json
import re
from pathlib import Path

import numpy as np
import pytest

pl = pytest.importorskip("polars")
pytest.importorskip("nbformat")
pytest.importorskip("pyarrow")

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_stage4", ROOT / "tools" / "build_stage4_notebook.py")
build4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build4)


@pytest.fixture(scope="module")
def ns():
    cat = pl.DataFrame({
        "track_id": ["a1", "b2", "c3", "d4", "e5", "f6"],
        "track_name": ["Hotel California - 2013 Remaster", "Run Fast", "Slow Burn", "Thunder Road", "Café del Mar", "Night Drive"],
        "artist": ["Eagles", "The Runners", "The Runners", "Bruce Springsteen", "Energy 52", "Eagles"],
        "genre": ["rock", "rock", "pop", "rock", "electronic", "rock"],
        "release_year": [1976, 1999, 2010, 1975, 1996, 1982],
        "tempo": [75, 170, 100, 85, 128, 168],
        "key": [9, 0, 6, 2, 11, 9], "mode": [0, 1, 1, 1, 0, 0],
        "popularity": [90.0, 50, 40, 70, 30, 20], "energy": [0.4, 0.9, 0.3, 0.8, 0.7, 0.8],
        "explicit": [0, 0, 1, 0, 0, 1], "deezer_id": [111.0, None, 333.0, None, None, None],
    })
    N = cat.height
    rng = np.random.default_rng(0)
    Z = rng.standard_normal((N, 8)).astype(np.float32)
    Z /= np.linalg.norm(Z, axis=1, keepdims=True)
    g = {
        "re": re, "json": json, "np": np, "pl": pl, "os": __import__("os"), "Path": Path, "SEED": 1,
        "cat": cat, "N": N, "Z_final": Z, "TEMPO_WEIGHT": 0.05, "TIE_CANDIDATES": 5,
        "tempo": cat["tempo"].to_numpy().astype(float), "BPM_L": cat["tempo"].to_numpy().astype(float),
        "genre_arr": np.array(cat["genre"].to_list()), "artist_id": np.unique(cat["artist"].to_numpy(), return_inverse=True)[1],
        "BUCKETS": [("rock", ["rock", "punk"]), ("pop", ["pop"]), ("electronic", ["edm", "house"])],
        "DATA": Path("."), "cc": None,
        "get_secret_quiet": lambda name: (_ for _ in ()).throw(KeyError(name)),
    }

    def tempo_match(t1, t2, tol=0.08):               # same as notebook cell 15
        ok = np.zeros(np.broadcast(t1, t2).shape, dtype=bool)
        for m in (0.5, 1.0, 2.0):
            ok |= np.abs(t2 / (t1 * m) - 1) <= tol
        return ok

    def closeness(q_bpm, c_bpm, tol=0.08):          # same as notebook cell 24
        q = q_bpm[:, None]
        err = np.min([np.abs(c_bpm / (q * m) - 1) for m in (1.0, 0.5, 2.0)], axis=0)
        out = np.clip(1 - err / tol, 0, 1)
        return np.where(np.isfinite(out), out, 0.0)

    g.update(tempo_match=tempo_match, closeness=closeness, display=lambda x: None)
    for kind, src in build4.SECTIONS:
        if kind == "code" and "identify(result=fake_audd)" not in src and "search_catalog(bpm" not in src:
            exec(src, g)
    return g


def test_lookup_by_messy_title_and_by_ids(ns):
    i, how = ns["find_in_catalog"]("HOTEL CALIFORNIA (Live)", "Eagles feat. Someone")
    assert i == 0 and how.startswith("title")
    assert ns["find_in_catalog"](spotify_id="d4") == (3, "spotify id")
    assert ns["find_in_catalog"](deezer_id=333)[0] == 2
    assert ns["find_in_catalog"]("Hotel California", "Totally Different")[0] is None
    assert ns["identify"](result=None)["index"] is None
    assert ns["identify"](result={"title": "Slow Burn", "artist": "The Runners", "spotify": {"id": "zzz"}})["index"] == 2


def test_filters(ns):
    f = ns["filter_mask"]
    assert list(np.where(f(bpm=170))[0]) == [1, 3, 5]            # 170, half time (85) and 168
    assert list(np.where(f(key="A minor"))[0]) == [0, 5]
    assert list(np.where(f(key="C"))[0]) == [1]
    assert list(np.where(f(genres="rock", years=(1980, 1999)))[0]) == [1, 5]
    assert list(np.where(f(artist="eagles", clean=True))[0]) == [0]
    assert ns["parse_key"]("Bb major") == (10, 1) and ns["parse_key"]("F#") == (6, None)


def test_recommend_and_search(ns):
    r = ns["recommend"](0, k=3)
    assert 0 not in r and len(r) == 3
    r = ns["recommend"](0, k=3, same_artist=False)
    assert 5 not in r                                            # row 5 is also by Eagles
    out = ns["search_catalog"](genres="rock", k=2)
    assert out["track_name"].tolist()[0].startswith("Hotel")      # most popular rock song first


def test_builds_without_touching_stage3(tmp_path, monkeypatch):
    src = ROOT / "notebooks" / "stage3_train_evaluate.ipynb"
    before = src.read_bytes()
    monkeypatch.setattr(build4, "DST", tmp_path / "s4.ipynb")
    build4.build()
    assert src.read_bytes() == before
    nb = json.loads((tmp_path / "s4.ipynb").read_text(encoding="utf8"))
    text = "\n".join("".join(c["source"]) for c in nb["cells"])
    assert 'dest = "curated/"' in text and 'HF_REPO = "akshayaGPT/beat-recommender-stage4"' in text and "\"akshayaGPT/beat-recommender\"" not in text   # never the live model repo
