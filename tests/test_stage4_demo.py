"""Imports demo_santi/app.py with tiny fake model files and a stub audio encoder, and exercises the new logic."""
import importlib.util
import json
import sys
import types
from pathlib import Path

import numpy as np
import pytest

for m in ("polars", "torch", "faiss", "gradio"):
    pytest.importorskip(m)
import faiss
import polars as pl
import torch
import torch.nn as nn

ROOT = Path(__file__).resolve().parents[1]
N = 3000


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    A = tmp_path_factory.mktemp("assets")
    rng = np.random.default_rng(0)
    genres = ["rock", "pop", "metal", "latin"]
    pl.DataFrame({
        "track_id": [f"sp{i:05d}" for i in range(N)],
        "name": ["Hotel California - 2013 Remaster"] + [f"Song {i}" for i in range(1, N)],
        "artist": ["Eagles"] + [f"Artist {i % 300}" for i in range(1, N)],
        "genre": [genres[i % 4] for i in range(N)], "release_year": rng.integers(1980, 2025, N).tolist(),
        "popularity": rng.random(N).tolist(), "tempo": rng.choice([85, 120, 128, 168, 170], N).tolist(),
        "explicit": rng.integers(0, 2, N).tolist(), "deezer_id": [float(i) if i % 3 == 0 else None for i in range(N)],
        **{f: rng.random(N).tolist() for f in ("energy", "valence", "danceability", "acousticness", "instrumentalness", "speechiness")},
        "spotify_url": ["u"] * N, "deezer_url": [None] * N,
    }).write_parquet(A / "catalog.parquet")
    G = rng.standard_normal((N, 128)).astype(np.float32); G /= np.linalg.norm(G, axis=1, keepdims=True)
    S = rng.standard_normal((N, 768)).astype(np.float32); S /= np.linalg.norm(S, axis=1, keepdims=True)
    idx = faiss.IndexFlatIP(128); idx.add(G); faiss.write_index(idx, str(A / "index.faiss"))
    np.save(A / "style.npy", S.astype(np.float16)); np.save(A / "style_center.npy", np.zeros(768, np.float32))
    head = nn.Sequential(nn.Linear(768, 512), nn.GELU(), nn.Dropout(0.1), nn.Linear(512, 128))
    torch.save({"state_dict": {f"net.{k}": v for k, v in head.state_dict().items()}, "mu": np.zeros(768, np.float32),
                "sigma": np.ones(768, np.float32), "d_in": 768, "d_out": 128}, A / "head.pt")
    json.dump({"style_model": "mert", "alpha_style": 0.6, "tempo_weight": 0.05, "tempo_candidates": 50}, open(A / "blend.json", "w"))

    class Stub:                                        # the new logic never needs real audio here
        sr = 24000
        def __init__(self, device="cpu"): pass
    enc = types.ModuleType("encoder"); enc.BPM_SR = 22050; enc.MertEncoder = enc.ClapEncoder = Stub
    mp = pytest.MonkeyPatch()
    mp.setitem(sys.modules, "encoder", enc); mp.setenv("LOCAL_ASSETS", str(A))
    spec = importlib.util.spec_from_file_location("stage4_app", ROOT / "demo_santi" / "app.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    yield mod
    mp.undo()


def test_lookup(app):
    assert app.find_in_catalog("HOTEL CALIFORNIA (Live)", "Eagles feat. X")[0] == 0
    assert app.find_in_catalog(spotify_id="sp00007") == (7, "spotify id") and app.find_in_catalog(deezer_id=9)[0] == 9
    assert app.find_in_catalog("Nope", "Nobody")[0] is None


def test_search_render_and_audd_cache(app, tmp_path, monkeypatch):
    clip = tmp_path / "c.wav"; clip.write_bytes(b"x" * 100)
    calls = []
    monkeypatch.setattr(app, "AUDD_TOKEN", "t")
    monkeypatch.setattr(app, "audd_identify", lambda path: calls.append(path) or {"title": "Hotel California", "artist": "Eagles"})
    page, q = app.search(str(clip), 0.4)
    app.search(str(clip), 0.4)                                          # same clip again: no second AudD call
    assert len(calls) == 1 and q["self"] == 0 and "AudD heard" in page and page.count("br-card__row") == 10


def test_recognised_song_is_shown_above_its_sound_alikes(app, tmp_path, monkeypatch):
    clip = tmp_path / "known.wav"; clip.write_bytes(b"x")
    monkeypatch.setattr(app, "identify_clip", lambda p: (5, "AudD heard: Song 5 - Artist 5"))
    page, q = app.search(str(clip), 0.15)
    assert q["self"] == 5
    assert page.index("You played") < page.index("01.")                 # reference card first, then the matches
    assert "sound like it are less popular" in page and "Popularity of these sound-alikes" in page
    assert page.count("open.spotify.com/embed/track/sp00005") == 1       # the song itself is not a recommendation


def test_recognised_song_is_not_recommended_back(app, monkeypatch):
    q = app.catalog_query(5)
    app.TITLE_KEY[7], app.ARTIST_KEY[7] = app.TITLE_KEY[5], app.ARTIST_KEY[5]    # row 7: another release of song 5
    try:
        ids, _ = app.rank(q, 0.15)
        assert len(ids) == app.TOP_K and 5 not in ids and 7 not in ids
        keys = [(app.TITLE_KEY[i], app.ARTIST_KEY[i]) for i in ids]
        assert len(set(keys)) == len(keys)                                   # no song listed twice
        monkeypatch.setattr(app, "EXCLUDE_SAME_ARTIST", True)                # optional: other artists only
        ids, _ = app.rank(q, 0.15)
        assert all(app.ARTIST_KEY[i] != app.ARTIST_KEY[5] for i in ids)
    finally:
        app.TITLE_KEY[7] = app.norm(app.ROWS[7]["name"]); app.ARTIST_KEY[7] = app.lead_artist(app.ROWS[7]["artist"])
