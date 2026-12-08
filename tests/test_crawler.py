import argparse
import io
import asyncio
import importlib
import sqlite3

import polars as pl
import pytest

import crawler


def _tracks(path, n=200):
    pl.DataFrame({
        "track_id": [f"trk{i:04d}" for i in range(n)],
        "isrc": [f"USABC2100{i:03d}" for i in range(n)],
        "track_name": ["x"] * n,
        "popularity": [1 - i / n for i in range(n)],
    }).write_parquet(path)


def _args(tmp_path, **kw):
    a = dict(tracks=str(tmp_path / "tracks.parquet"), db=str(tmp_path / "state.db"),
             local_dir=str(tmp_path / "out"), workers=8, api_rate=200.0, cdn_rate=200.0,
             max_attempts=3, contact="test")
    a.update(kw)
    return argparse.Namespace(**a)


@pytest.fixture
def setup(tmp_path, deezer, monkeypatch):
    monkeypatch.delenv("AZURE_STORAGE_CONNECTION_STRING", raising=False)
    monkeypatch.setattr(crawler, "API", deezer + "/track/isrc:{}")
    monkeypatch.setattr(crawler, "CDN_PAUSE", 0.01)
    _tracks(tmp_path / "tracks.parquet")
    return tmp_path


def test_full_crawl_handles_quota_and_writes_manifest(setup):
    asyncio.run(crawler.cmd_run(_args(setup)))
    counts = crawler.counts(sqlite3.connect(setup / "state.db"))
    assert counts == {"done": 160, "no_match": 20, "no_preview": 20}   # quota and CDN 429s were retried
    assert len(list((setup / "out" / "previews").glob("*.mp3"))) == 160
    m = pl.read_parquet(setup / "out" / "manifest.parquet")
    assert m.height == 200 and m["status"].null_count() == 0


def test_resume_skips_finished_tracks(setup):
    db = crawler.open_db(str(setup / "state.db"))
    crawler.load_tracks(db, str(setup / "tracks.parquet"))
    db.execute("UPDATE tracks SET status='done' WHERE rowid <= 150"); db.commit()
    asyncio.run(crawler.cmd_run(_args(setup)))
    previews = list((setup / "out" / "previews").glob("*.mp3"))
    assert len(previews) < 50                           # only the remaining 50 were fetched


def test_aci_reconcile_and_checkpoint(setup, blob, monkeypatch):
    """A restarted container with no saved progress must skip clips already in Blob."""
    work = setup
    monkeypatch.setenv("WORK_DIR", str(work))
    monkeypatch.setenv("LOCAL_DB", str(work / "local.db"))
    monkeypatch.setenv("CHECKPOINT_SECONDS", "1")
    monkeypatch.setenv("API_RATE", "200"); monkeypatch.setenv("CDN_RATE", "200")
    monkeypatch.setenv("AZURE_STORAGE_CONNECTION_STRING", "fake")
    for i in range(0, 100, 2):                          # 50 previews already uploaded
        blob.store[f"previews/trk{i:04d}.mp3"] = b"x"

    class Store:
        cc = blob
        def __init__(self):
            self.puts = []
        async def put(self, name, data):
            self.puts.append(name); blob.store[name] = data
        def describe(self):
            return "fake blob"
    store = Store()
    monkeypatch.setattr(crawler, "make_store", lambda local_dir: store)

    import aci_run
    importlib.reload(aci_run)
    aci_run.main()

    refetched = [p for p in store.puts if p.startswith("previews/")
                 and int(p[len("previews/trk"):-4]) % 2 == 0 and int(p[len("previews/trk"):-4]) < 100]
    assert refetched == []
    assert (work / "state.db").exists()                 # checkpoint written to the "share"
    assert "manifest.parquet" in blob.store


def test_export_with_nulls_before_values(tmp_path):
    """Regression: the manifest export crashed when a column was NULL in the
    first rows (e.g. no errors yet) and had values later."""
    _tracks(tmp_path / "tracks.parquet", n=300)
    db = crawler.open_db(str(tmp_path / "state.db"))
    crawler.load_tracks(db, str(tmp_path / "tracks.parquet"))
    db.execute("UPDATE tracks SET status='done' WHERE rowid <= 250")
    db.execute("UPDATE tracks SET status='failed', error='HTTP 429', deezer_id=123 WHERE rowid > 250")
    db.commit()

    class Store:
        data = {}
        async def put(self, name, b): self.data[name] = b
        def describe(self): return "memory"
    st = Store()
    asyncio.run(crawler.export(db, str(tmp_path / "tracks.parquet"), st))
    m = pl.read_parquet(io.BytesIO(st.data["manifest.parquet"]))
    assert m.height == 300 and m["error"].drop_nulls().to_list() == ["HTTP 429"] * 50


def test_songs_failed_by_cdn_429_are_retried(setup):
    asyncio.run(crawler.cmd_run(_args(setup)))
    db = sqlite3.connect(setup / "state.db")
    db.execute("UPDATE tracks SET status='failed', attempts=3, error='429 Too Many Requests' WHERE rowid <= 5")
    db.execute("UPDATE tracks SET status='failed', attempts=3, error='something else' WHERE rowid = 6")
    db.commit(); db.close()
    asyncio.run(crawler.cmd_run(_args(setup)))
    st = dict(sqlite3.connect(setup / "state.db").execute("SELECT rowid, status FROM tracks WHERE rowid <= 6").fetchall())
    assert all(st[i] in ("done", "no_match", "no_preview") for i in range(1, 6))
    assert st[6] == "failed"
